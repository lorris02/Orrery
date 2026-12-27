from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from zlib import crc32

import httpx2
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import (
    CurrentFollower,
    FollowerEvent,
    GithubAccount,
    Repo,
    RepoEvent,
    ScheduledWork,
)
from app.services import work
from app.services.checks import check_account
from app.services.github import GithubError, GithubRateLimitError
from tests.fake_github import FakeGithub, connect, repo_json
from tests.helpers import finish, start

Answer = Callable[[httpx2.Request], httpx2.Response | None]


class Interceptor:
    """Answers a request instead of the fake GitHub, when it wants to."""

    answer: Answer | None = None

    def fail(self, path: str, status: int, **options: object) -> None:
        def answer(request: httpx2.Request) -> httpx2.Response | None:
            if path not in request.url.path:
                return None
            return httpx2.Response(status, **({"json": {}} | options))  # type: ignore[arg-type]

        self.answer = answer


@pytest.fixture
def instead(github: FakeGithub, monkeypatch: pytest.MonkeyPatch) -> Interceptor:
    interceptor = Interceptor()

    def handle(request: httpx2.Request) -> httpx2.Response:
        answer = interceptor.answer(request) if interceptor.answer else None
        if answer is not None:
            github.requests.append(request)
        return answer or github(request)

    monkeypatch.setattr(
        "app.services.github.new_client",
        lambda: httpx2.Client(transport=httpx2.MockTransport(handle)),
    )
    return interceptor


@pytest.fixture
def account(
    client: TestClient, db: Session, github: FakeGithub, instead: Interceptor, logged_in: str
) -> GithubAccount:
    github.followers = ["ann", "bob"]
    github.installation = 77
    connect(client)
    account = db.scalars(select(GithubAccount)).one()
    check_account(db, account.id)
    return account


def job(db: Session, kind: str) -> ScheduledWork:
    query = select(ScheduledWork).where(ScheduledWork.kind == kind)
    return db.scalars(query.execution_options(populate_existing=True)).one()


def run(db: Session, kind: str, times: int = 1) -> None:
    for _ in range(times):
        for row in db.scalars(select(ScheduledWork)):
            wait = timedelta(seconds=-1) if row.kind == kind else timedelta(days=1)
            row.due_at = datetime.now(UTC) + wait
        db.commit()
        work.run_due()


def events(db: Session) -> list[tuple[str, str | None]]:
    query = select(FollowerEvent.type, FollowerEvent.actor_login).order_by(FollowerEvent.id)
    return [(kind, login) for kind, login in db.execute(query)]


@pytest.mark.parametrize("others", [0, 30])
def test_name_taken_over_by_another_follower(
    db: Session, github: FakeGithub, account: GithubAccount, others: int
) -> None:
    github.followers += [f"p{number}" for number in range(others)]
    check_account(db, account.id)
    before = len(events(db))
    github.followers = github.followers[:2]
    github.follower_ids["ann"] = 424242
    github.left_out = {"ann"}
    check_account(db, account.id)

    assert ("unfollow", "ann") in events(db)[before:]
    assert ("follow", "ann") in events(db)[before:]
    ids = select(CurrentFollower.follower_github_id).where(CurrentFollower.follower_login == "ann")
    assert db.scalars(ids).all() == [424242]


def test_follower_github_confirms_is_kept(
    db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    names = [f"p{number}" for number in range(30)]
    github.followers = names
    check_account(db, account.id)
    github.followers, github.follower_total = [], 30
    check_account(db, account.id)
    github.followers, github.left_out = names[:27], set(names[27:])
    before = events(db)
    check_account(db, account.id)
    github.followers = []
    check_account(db, account.id)

    assert events(db) == before


def test_older_answers_do_not_replace_newer_ones(
    db: Session, github: FakeGithub, account: GithubAccount, instead: Interceptor
) -> None:
    old = [dict(repo) for repo in github.repos]

    def answer(request: httpx2.Request) -> httpx2.Response | None:
        if request.url.path != "/users/octo-test/repos":
            return None
        # While the hourly check waits for this list, the user refreshes and sees a new star.
        instead.answer = None
        github.repos[1]["stargazers_count"] = 41
        github.installation = 78
        check_account(db, account.id, started_by_user=True)
        return httpx2.Response(200, json=old)

    instead.answer = answer
    check_account(db, account.id)

    assert db.scalars(select(Repo.stars).where(Repo.name == "popular")).one() == 41
    assert db.scalars(select(RepoEvent.type)).all() == ["star"]
    db.refresh(account)
    assert account.installation_id == 78


def test_short_page_with_a_next_page(
    db: Session, github: FakeGithub, account: GithubAccount, instead: Interceptor
) -> None:
    names = [f"p{number:03}" for number in range(250)]
    github.followers = names
    check_account(db, account.id)
    before = events(db)

    def answer(request: httpx2.Request) -> httpx2.Response | None:
        if not request.url.path.endswith("/followers"):
            return None
        page = int(request.url.params["page"])
        batch = names[(page - 1) * 100 : page * 100][1 if page == 1 else 0 :]
        link = {"link": '<https://api.github.com/x>; rel="next"'} if page < 3 else {}
        people = [{"login": name, "id": crc32(name.encode())} for name in batch]
        return httpx2.Response(200, json=people, headers=link)

    instead.answer = answer
    github.left_out = set(names)
    check_account(db, account.id)
    check_account(db, account.id)

    assert events(db) == before


def test_install_during_a_traffic_run_is_read_at_once(
    client: TestClient, db: Session, github: FakeGithub, instead: Interceptor, logged_in: str
) -> None:
    connect(client)

    def answer(request: httpx2.Request) -> httpx2.Response | None:
        if "/traffic/" not in request.url.path:
            return None
        instead.answer = None
        github.installation = 77
        client.get("/github/installed", follow_redirects=False)
        github.requests.clear()
        return httpx2.Response(403, json={}, headers={"x-ratelimit-remaining": "4000"})

    instead.answer = answer
    run(db, "traffic")

    read = [request.url.path for request in github.requests]
    assert {
        "/repos/octo-test/small/traffic/views",
        "/repos/octo-test/popular/traffic/views",
    } <= set(read)


def test_repo_added_to_an_install_is_read_at_once(
    client: TestClient, db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    run(db, "traffic")
    client.get("/github/installed", follow_redirects=False)

    assert job(db, "traffic").due_at <= datetime.now(UTC)
    assert db.scalars(select(Repo.traffic_saved_on)).all() == [None, None]
    db.refresh(account)
    assert account.traffic_read_at is not None


def test_brief_401_answers_do_not_end_tracking(
    client: TestClient, db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    github.revoked = True
    run(db, "check", times=5)
    db.refresh(account)
    assert account.access_lost_at is None
    assert job(db, "check").due_at > datetime.now(UTC) + timedelta(minutes=40)

    run(db, "check")
    db.refresh(account)
    assert account.access_lost_at is not None


def test_working_refresh_brings_tracking_back(
    client: TestClient, db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    account.access_lost_at = datetime.now(UTC)
    db.commit()
    client.post("/repos/import")

    assert client.get("/github").json()["needs_reconnect"] is False


def test_reconnecting_during_the_last_try_keeps_tracking(
    client: TestClient,
    db: Session,
    github: FakeGithub,
    account: GithubAccount,
    instead: Interceptor,
) -> None:
    github.revoked = True
    run(db, "check", times=5)

    def answer(request: httpx2.Request) -> httpx2.Response:
        instead.answer = None
        github.revoked = False
        connect(client)
        return httpx2.Response(401, json={})

    instead.answer = answer
    run(db, "check")

    db.refresh(account)
    assert account.access_lost_at is None


def test_rate_limit_that_is_only_named_in_the_text(
    db: Session, account: GithubAccount, instead: Interceptor
) -> None:
    text = "You have exceeded a secondary rate limit."
    instead.fail("/user", 403, json={"message": text})
    with pytest.raises(GithubRateLimitError):
        check_account(db, account.id)


@pytest.mark.parametrize(
    "headers", [{"x-ratelimit-reset": "1"}, {"retry-after": "-5"}, {"retry-after": "34560000"}]
)
def test_wait_is_kept_in_a_sensible_range(
    db: Session, github: FakeGithub, account: GithubAccount, headers: dict[str, str]
) -> None:
    github.limit_headers = headers | {"x-ratelimit-remaining": "0"}
    run(db, "check")

    wait = job(db, "check").due_at - datetime.now(UTC)
    assert timedelta(seconds=50) < wait <= timedelta(days=1)


@pytest.mark.parametrize("path", ["/user", "/followers", "/repos", "/installations"])
@pytest.mark.parametrize("body", [None, [None], "text"])
def test_odd_answers_are_github_errors(
    db: Session, account: GithubAccount, instead: Interceptor, path: str, body: object
) -> None:
    def answer(request: httpx2.Request) -> httpx2.Response | None:
        return httpx2.Response(200, json=body) if request.url.path.endswith(path) else None

    instead.answer = answer
    with pytest.raises(GithubError):
        check_account(db, account.id)


@pytest.mark.parametrize("body", [None, [], "text"])
def test_odd_token_answer_is_reported(
    client: TestClient, instead: Interceptor, logged_in: str, body: object
) -> None:
    instead.fail("access_token", 200, json=body)

    assert finish(client, code="x", state=start(client)).endswith("github=failed")


def test_installation_is_found_among_many(
    client: TestClient,
    db: Session,
    github: FakeGithub,
    account: GithubAccount,
    instead: Interceptor,
) -> None:
    found: list[dict[str, object]] = [{"id": 1, "account": None}]
    found += [{"id": number, "account": {"id": number}} for number in range(2, 101)]
    found.append({"id": 77, "account": {"id": github.user_id}})

    def answer(request: httpx2.Request) -> httpx2.Response | None:
        if request.url.path != "/user/installations":
            return None
        page = int(request.url.params["page"])
        return httpx2.Response(200, json={"installations": found[(page - 1) * 100 : page * 100]})

    instead.answer = answer
    check_account(db, account.id)

    assert client.get("/github").json()["app_installed"] is True


@pytest.mark.parametrize("status", [403, 451, 500])
def test_bad_readme_does_not_fail_a_refresh(
    client: TestClient,
    db: Session,
    github: FakeGithub,
    account: GithubAccount,
    instead: Interceptor,
    status: int,
) -> None:
    github.repos.append(repo_json(12, "zed"))
    github.readmes["zed"] = "<p>z</p>"
    instead.fail("/small/readme", status)
    client.post("/repos/import")

    assert client.get("/repos").json()["import_status"] == "idle"
    assert db.scalars(select(Repo.readme_html).where(Repo.name == "zed")).one() == "<p>z</p>"


def test_missed_readme_is_read_by_the_next_check(
    db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    github.repos.append(repo_json(12, "zed"))
    github.readmes["zed"] = "<p>z</p>"
    github.readme_status = 500
    check_account(db, account.id)
    github.readme_status = 200
    check_account(db, account.id)
    github.requests.clear()
    check_account(db, account.id)

    assert db.scalars(select(Repo.readme_html).where(Repo.name == "zed")).one() == "<p>z</p>"
    assert not any(request.url.path.endswith("/readme") for request in github.requests)


def test_repo_without_a_readme_shows_none(client: TestClient, account: GithubAccount) -> None:
    repos = {repo["name"]: repo["id"] for repo in client.get("/repos").json()["repos"]}

    assert client.get(f"/repos/{repos['small']}").json()["readme_html"] is None


def test_all_events_are_counted_once(db: Session, account: GithubAccount) -> None:
    check_account(db, account.id)

    assert db.scalar(select(func.count()).select_from(RepoEvent)) == 0

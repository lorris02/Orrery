from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import jobs
from app.celery_app import celery_app
from app.models import (
    CurrentFollower,
    FollowerCount,
    FollowerEvent,
    GithubAccount,
    Repo,
    RepoEvent,
)
from app.services.checks import check_account
from app.services.github import GithubError, GithubRateLimitError
from tests.fake_github import FakeGithub, connect, repo_json
from tests.helpers import Outbox, log_in, sign_up, verify


@pytest.fixture
def account(client: TestClient, db: Session, github: FakeGithub, logged_in: str) -> GithubAccount:
    github.followers = ["ann", "bob"]
    connect(client)
    account = db.scalars(select(GithubAccount)).one()
    check_account(db, account.id)
    return account


def follower_events(db: Session) -> list[tuple[str, str]]:
    query = select(FollowerEvent.type, FollowerEvent.actor_login).order_by(FollowerEvent.id)
    return [(kind, login) for kind, login in db.execute(query)]


def repo_events(db: Session) -> list[tuple[str, str, int, str | None]]:
    query = (
        select(Repo.name, RepoEvent.type, RepoEvent.amount, RepoEvent.actor_login)
        .join(Repo, Repo.id == RepoEvent.repo_id)
        .order_by(RepoEvent.id)
    )
    return [(name, kind, amount, actor) for name, kind, amount, actor in db.execute(query)]


def current_followers(db: Session) -> set[str]:
    return set(db.scalars(select(CurrentFollower.follower_login)))


def test_first_check_records_followers_without_events(db: Session, account: GithubAccount) -> None:
    assert current_followers(db) == {"ann", "bob"}
    assert follower_events(db) == []
    assert repo_events(db) == []


def test_follow_and_unfollow_create_events(
    db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    github.followers = ["bob", "cat"]
    check_account(db, account.id)

    assert sorted(follower_events(db)) == [("follow", "cat"), ("unfollow", "ann")]
    assert current_followers(db) == {"bob", "cat"}


def test_checking_again_without_changes_adds_nothing(
    db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    github.followers = ["ann", "bob", "cat"]
    check_account(db, account.id)
    check_account(db, account.id)

    assert follower_events(db) == [("follow", "cat")]


def test_first_follower_ever_creates_an_event(
    client: TestClient, db: Session, github: FakeGithub, logged_in: str
) -> None:
    connect(client)
    account_id = db.scalars(select(GithubAccount.id)).one()
    check_account(db, account_id)
    github.followers = ["ann"]
    check_account(db, account_id)

    assert follower_events(db) == [("follow", "ann")]


def test_followers_on_every_page_are_read(
    db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    github.followers = [f"user-{n}" for n in range(250)]
    check_account(db, account.id)

    assert len(current_followers(db)) == 250


def test_follower_count_has_one_row_per_day(
    db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    github.followers = ["ann", "bob", "cat"]
    check_account(db, account.id)

    row = db.scalars(select(FollowerCount).execution_options(populate_existing=True)).one()
    assert row.count == 3
    assert row.date == datetime.now(UTC).date()


def test_star_changes_create_events_with_amounts(
    db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    github.repos = [
        repo_json(1, "small", stargazers_count=0),
        repo_json(9_000_000_000, "popular", stargazers_count=42, forks_count=5),
    ]
    check_account(db, account.id)

    assert sorted(repo_events(db)) == [
        ("popular", "fork", 3, None),
        ("popular", "star", 2, None),
        ("small", "unstar", 1, None),
    ]
    popular = db.scalars(select(Repo).where(Repo.name == "popular")).one()
    assert (popular.stars, popular.forks) == (42, 5)


def test_new_forks_create_one_event_with_the_amount(
    db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    github.repos = [repo_json(1, "small", forks_count=4)]
    check_account(db, account.id)
    check_account(db, account.id)

    assert repo_events(db) == [("small", "fork", 2, None)]


def test_deleted_forks_are_saved_without_an_event(
    db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    github.repos = [repo_json(1, "small", forks_count=0)]
    check_account(db, account.id)

    assert repo_events(db) == []
    assert db.scalars(select(Repo.forks).where(Repo.name == "small")).one() == 0


def test_manual_import_does_not_swallow_star_events(
    client: TestClient, db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    github.repos = [repo_json(1, "small", stargazers_count=4)]
    client.post("/repos/import")
    check_account(db, account.id)

    assert repo_events(db) == [("small", "star", 3, None)]


def test_new_repo_is_added_with_readme_and_no_star_event(
    db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    github.repos.append(repo_json(77, "fresh", stargazers_count=9))
    github.readmes["fresh"] = "<p>New</p>"
    check_account(db, account.id)

    fresh = db.scalars(select(Repo).where(Repo.name == "fresh")).one()
    assert fresh.readme_html == "<p>New</p>"
    assert repo_events(db) == []


def test_username_change_is_followed(
    db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    github.login = "octo-renamed"
    github.followers.append("cat")
    check_account(db, account.id)

    assert account.username == "octo-renamed"
    assert follower_events(db) == [("follow", "cat")]


def test_github_error_changes_nothing(
    db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    github.followers_status = 500
    with pytest.raises(GithubError):
        check_account(db, account.id)
    db.rollback()

    assert current_followers(db) == {"ann", "bob"}
    assert follower_events(db) == []


def test_check_stops_when_allowance_is_low(
    db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    github.followers = [f"user-{n}" for n in range(250)]
    github.remaining = 499
    github.requests.clear()
    with pytest.raises(GithubRateLimitError):
        check_account(db, account.id)
    db.rollback()

    paged = [request for request in github.requests if "page" in request.url.params]
    assert len(paged) == 1
    assert follower_events(db) == []


def test_import_may_use_the_reserve(
    client: TestClient, github: FakeGithub, account: GithubAccount
) -> None:
    github.remaining = 499
    client.post("/repos/import")

    assert client.get("/repos").json()["import_status"] == "idle"


def test_disconnected_account_is_skipped(client: TestClient, db: Session) -> None:
    check_account(db, 0)


@pytest.fixture
def job_session(db: Session, monkeypatch: pytest.MonkeyPatch) -> None:
    @contextmanager
    def test_session() -> Iterator[Session]:
        yield db

    monkeypatch.setattr("app.jobs.SessionLocal", test_session)


def test_hourly_job_queues_one_check_per_account(
    client: TestClient,
    db: Session,
    github: FakeGithub,
    outbox: Outbox,
    account: GithubAccount,
    job_session: None,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    other = f"{uuid4().hex}@example.com"
    verify(client, other, sign_up(client, outbox, other))
    log_in(client, other)
    github.user_id = 6_000_000_000
    connect(client)
    queued: list[int] = []
    monkeypatch.setattr(jobs.check_account_job, "delay", queued.append)

    jobs.check_all_accounts.apply()

    assert sorted(queued) == sorted(db.scalars(select(GithubAccount.id)))
    assert len(queued) == 2


def test_hourly_job_is_scheduled_every_hour() -> None:
    schedule = celery_app.conf.beat_schedule["hourly-checks"]["schedule"]
    due = schedule.remaining_estimate(datetime.now(UTC))

    assert due <= timedelta(hours=1)
    assert len(schedule.minute) == 1
    assert len(schedule.hour) == 24


def test_check_job_retries_errors_but_not_a_low_allowance(
    db: Session, github: FakeGithub, account: GithubAccount, job_session: None
) -> None:
    github.followers_status = 500
    github.requests.clear()
    assert jobs.check_account_job.apply(args=(account.id,)).failed()
    assert sum(request.url.path.endswith("/followers") for request in github.requests) == 4

    github.followers_status = 200
    github.remaining = 10
    github.requests.clear()
    assert not jobs.check_account_job.apply(args=(account.id,)).failed()
    assert sum(request.url.path.endswith("/followers") for request in github.requests) == 1


def test_disconnecting_deletes_tracking_rows(
    client: TestClient, db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    github.followers = ["cat"]
    github.repos = [repo_json(1, "small", stargazers_count=4)]
    check_account(db, account.id)
    client.delete("/github")

    for model in (CurrentFollower, FollowerCount, FollowerEvent, RepoEvent):
        assert db.scalar(select(func.count()).select_from(model)) == 0

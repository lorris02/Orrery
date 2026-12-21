from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qs
from uuid import uuid4

import httpx2
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.models import GithubAccount, Repo, User
from app.security import decrypt
from tests.helpers import Outbox, finish, log_in, sign_up, start, verify

README = "<h1>Hello</h1>"


def repo_json(repo_id: int, name: str, **changes: object) -> dict[str, object]:
    return {
        "id": repo_id,
        "name": name,
        "private": False,
        "description": f"About {name}",
        "language": "Python",
        "stargazers_count": repo_id,
        "forks_count": 2,
    } | changes


class FakeGithub:
    def __init__(self) -> None:
        self.user_id = 5_000_000_000
        self.repos = [
            repo_json(1, "small"),
            repo_json(9_000_000_000, "popular", stargazers_count=40),
        ]
        self.readmes = {"popular": README}
        self.requests: list[httpx2.Request] = []
        self.valid_token = "fake-access-1"
        self.refresh_works = True
        self.api_status = 200
        self.readme_status = 200

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(request)
        if request.url.host == "github.com":
            form = parse_qs(request.content.decode())
            if form.get("grant_type") == ["refresh_token"]:
                if not self.refresh_works:
                    return httpx2.Response(200, json={"error": "bad_refresh_token"})
                assert form["refresh_token"] == ["fake-refresh-1"]
                self.valid_token = "fake-access-2"
                return self.tokens("2")
            return self.tokens("1")

        if request.headers["authorization"] != f"Bearer {self.valid_token}":
            return httpx2.Response(401, json={})
        path = request.url.path
        if path == "/user":
            return httpx2.Response(200, json={"id": self.user_id, "login": "octo-test"})
        if self.api_status != 200:
            return httpx2.Response(self.api_status, json={})
        if path == "/users/octo-test/repos":
            page, size = int(request.url.params["page"]), int(request.url.params["per_page"])
            return httpx2.Response(200, json=self.repos[(page - 1) * size : page * size])
        name = path.removeprefix("/repos/octo-test/").removesuffix("/readme")
        if self.readme_status != 200:
            return httpx2.Response(self.readme_status, json={})
        if name in self.readmes:
            assert request.headers["accept"] == "application/vnd.github.html+json"
            return httpx2.Response(200, text=self.readmes[name])
        return httpx2.Response(404, json={})

    def tokens(self, number: str) -> httpx2.Response:
        return httpx2.Response(
            200,
            json={
                "access_token": f"fake-access-{number}",
                "refresh_token": f"fake-refresh-{number}",
                "expires_in": 28800,
            },
        )


@pytest.fixture
def github(monkeypatch: pytest.MonkeyPatch, db: Session) -> FakeGithub:
    @contextmanager
    def test_session() -> Iterator[Session]:
        yield db

    fake = FakeGithub()
    monkeypatch.setattr(
        "app.services.github.new_client",
        lambda: httpx2.Client(transport=httpx2.MockTransport(fake)),
    )
    monkeypatch.setattr("app.services.repos.SessionLocal", test_session)
    return fake


def connect(client: TestClient) -> None:
    assert finish(client, code="fake-code", state=start(client)).endswith("github=connected")


def test_connecting_imports_public_repos(
    client: TestClient, github: FakeGithub, logged_in: str
) -> None:
    connect(client)

    body = client.get("/repos").json()
    assert body["import_status"] == "idle"
    assert [repo["name"] for repo in body["repos"]] == ["popular", "small"]
    popular = body["repos"][0]
    assert popular["stars"] == 40
    assert popular["forks"] == 2
    assert popular["language"] == "Python"
    assert popular["description"] == "About popular"
    assert "readme_html" not in popular


def test_repo_detail_has_readme(client: TestClient, github: FakeGithub, logged_in: str) -> None:
    connect(client)
    popular, small = client.get("/repos").json()["repos"]

    detail = client.get(f"/repos/{popular['id']}").json()
    assert detail["readme_html"] == README
    assert detail["url"] == "https://github.com/octo-test/popular"
    assert client.get(f"/repos/{small['id']}").json()["readme_html"] is None


def test_pages_never_call_github(client: TestClient, github: FakeGithub, logged_in: str) -> None:
    connect(client)
    github.requests.clear()

    repos = client.get("/repos").json()["repos"]
    client.get(f"/repos/{repos[0]['id']}")

    assert github.requests == []


def test_imports_every_page_and_skips_private_repos(
    client: TestClient, db: Session, github: FakeGithub, logged_in: str
) -> None:
    github.repos = [repo_json(n, f"repo-{n}") for n in range(1, 131)]
    github.repos.append(repo_json(500, "secret", private=True))
    connect(client)

    assert db.scalar(select(func.count()).select_from(Repo)) == 130
    assert db.scalar(select(Repo).where(Repo.name == "secret")) is None


def test_importing_again_updates_repos_without_duplicates(
    client: TestClient, github: FakeGithub, logged_in: str
) -> None:
    connect(client)
    before = {repo["id"] for repo in client.get("/repos").json()["repos"]}
    github.repos = [
        repo_json(1, "renamed", stargazers_count=50, language=None, description=None),
        repo_json(9_000_000_000, "popular", stargazers_count=7),
    ]
    github.readmes = {"renamed": README}

    assert client.post("/repos/import").status_code == 202

    repos = client.get("/repos").json()["repos"]
    assert {repo["id"] for repo in repos} == before
    assert [(repo["name"], repo["stars"]) for repo in repos] == [("renamed", 50), ("popular", 7)]
    assert repos[0]["language"] is None
    assert client.get(f"/repos/{repos[0]['id']}").json()["readme_html"] == README
    assert client.get(f"/repos/{repos[1]['id']}").json()["readme_html"] is None


def test_expired_token_is_renewed(
    client: TestClient, db: Session, github: FakeGithub, logged_in: str
) -> None:
    connect(client)
    account = db.scalars(select(GithubAccount)).one()
    account.token_expires_at = datetime.now(UTC) - timedelta(minutes=1)
    db.commit()

    client.post("/repos/import")

    assert client.get("/repos").json()["import_status"] == "idle"
    db.refresh(account)
    assert decrypt(account.access_token) == "fake-access-2"
    assert account.refresh_token is not None
    assert decrypt(account.refresh_token) == "fake-refresh-2"
    assert account.token_expires_at > datetime.now(UTC) + timedelta(hours=7)


def test_failed_renewal_is_reported_and_keeps_repos(
    client: TestClient, db: Session, github: FakeGithub, logged_in: str
) -> None:
    connect(client)
    account = db.scalars(select(GithubAccount)).one()
    account.token_expires_at = datetime.now(UTC) - timedelta(minutes=1)
    db.commit()
    github.refresh_works = False

    client.post("/repos/import")

    body = client.get("/repos").json()
    assert body["import_status"] == "failed"
    assert len(body["repos"]) == 2


@pytest.mark.parametrize("status", [401, 403, 500])
def test_failed_import_can_be_retried(
    client: TestClient, github: FakeGithub, logged_in: str, status: int
) -> None:
    github.api_status = status
    connect(client)
    assert client.get("/repos").json() == {"import_status": "failed", "repos": []}

    github.api_status = 200
    client.post("/repos/import")

    body = client.get("/repos").json()
    assert body["import_status"] == "idle"
    assert len(body["repos"]) == 2


def test_readme_error_keeps_saved_readmes(
    client: TestClient, github: FakeGithub, logged_in: str
) -> None:
    connect(client)
    github.readme_status = 500
    client.post("/repos/import")

    body = client.get("/repos").json()
    assert body["import_status"] == "failed"
    assert client.get(f"/repos/{body['repos'][0]['id']}").json()["readme_html"] == README


def test_only_one_import_runs_at_a_time(
    client: TestClient, github: FakeGithub, logged_in: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    connect(client)
    monkeypatch.setattr("app.services.repos.import_repos", lambda *args: None)

    assert client.post("/repos/import").status_code == 202
    assert client.get("/repos").json()["import_status"] == "running"
    assert client.post("/repos/import").status_code == 409


def test_import_needs_a_github_account(client: TestClient, logged_in: str) -> None:
    assert client.post("/repos/import").status_code == 409
    assert client.get("/repos").json() == {"import_status": "idle", "repos": []}


def test_sixth_import_is_blocked(client: TestClient, github: FakeGithub, logged_in: str) -> None:
    connect(client)
    for _ in range(5):
        assert client.post("/repos/import").status_code == 202

    assert client.post("/repos/import").status_code == 429


def test_users_only_see_their_own_repos(
    client: TestClient, github: FakeGithub, outbox: Outbox, logged_in: str
) -> None:
    connect(client)
    repo_id = client.get("/repos").json()["repos"][0]["id"]
    other = f"{uuid4().hex}@example.com"
    verify(client, other, sign_up(client, outbox, other))
    log_in(client, other)

    assert client.get("/repos").json()["repos"] == []
    assert client.get(f"/repos/{repo_id}").status_code == 404


def test_repo_moved_to_another_user_follows_its_owner(
    client: TestClient, db: Session, github: FakeGithub, outbox: Outbox, logged_in: str
) -> None:
    connect(client)
    other = f"{uuid4().hex}@example.com"
    verify(client, other, sign_up(client, outbox, other))
    log_in(client, other)
    github.user_id = 6_000_000_000
    connect(client)

    assert len(client.get("/repos").json()["repos"]) == 2
    assert db.scalar(select(func.count()).select_from(Repo)) == 2


def test_logged_out_visitors_are_refused(client: TestClient) -> None:
    assert client.get("/repos").status_code == 401
    assert client.get("/repos/1").status_code == 401
    assert client.post("/repos/import").status_code == 401


def test_deleting_user_deletes_repos(
    client: TestClient, db: Session, github: FakeGithub, logged_in: str
) -> None:
    connect(client)
    db.execute(delete(User).where(User.email == logged_in))

    assert db.scalar(select(func.count()).select_from(Repo)) == 0

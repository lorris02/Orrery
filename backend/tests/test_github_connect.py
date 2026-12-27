from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qs, urlparse
from uuid import uuid4

import httpx2
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.config import settings
from app.models import GithubAccount
from app.security import decrypt
from tests.helpers import Outbox, finish, log_in, sign_up, start, verify

ACCESS_TOKEN = "fake-access-token"
REFRESH_TOKEN = "fake-refresh-token"
SETTINGS_URL = f"{settings.frontend_url}/settings"
CONNECTED_URL = f"{settings.frontend_url}/?github=connected"


class FakeGithub:
    def __init__(self) -> None:
        self.requests: list[httpx2.Request] = []
        self.token_response: dict[str, object] = {
            "access_token": ACCESS_TOKEN,
            "refresh_token": REFRESH_TOKEN,
            "expires_in": 28800,
        }
        self.user = {"id": 5_000_000_000, "login": "octo-test", "followers": 0}
        self.status = 200

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(request)
        if request.url.host == "github.com":
            return httpx2.Response(self.status, json=self.token_response)
        return httpx2.Response(self.status, json=self.user)


@pytest.fixture
def github(monkeypatch: pytest.MonkeyPatch) -> FakeGithub:
    fake = FakeGithub()
    new_client: Callable[[], httpx2.Client] = lambda: httpx2.Client(  # noqa: E731
        transport=httpx2.MockTransport(fake)
    )
    monkeypatch.setattr("app.services.github.new_client", new_client)
    monkeypatch.setattr("app.services.repos.import_repos", lambda *args: None)
    return fake


def test_connect_redirects_to_github_without_scopes(client: TestClient, logged_in: str) -> None:
    location = client.get("/github/connect", follow_redirects=False).headers["location"]

    url = urlparse(location)
    query = parse_qs(url.query)
    assert f"{url.scheme}://{url.netloc}{url.path}" == "https://github.com/login/oauth/authorize"
    assert query["client_id"] == [settings.github_client_id]
    assert query["redirect_uri"] == [f"{settings.api_url}/github/callback"]
    assert len(query["state"][0]) >= 32
    assert "scope" not in query


def test_callback_saves_account_and_settings_show_username(
    client: TestClient, github: FakeGithub, logged_in: str
) -> None:
    assert client.get("/github").json()["username"] is None

    # The overview shows the import and, when it's missing, the button to install the app.
    assert finish(client, code="fake-code", state=start(client)) == CONNECTED_URL

    assert client.get("/github").json()["username"] == "octo-test"


def test_tokens_are_unreadable_in_database(
    client: TestClient, db: Session, github: FakeGithub, logged_in: str
) -> None:
    finish(client, code="fake-code", state=start(client))

    row = str(db.execute(text("SELECT * FROM github_accounts")).one())
    assert ACCESS_TOKEN not in row
    assert REFRESH_TOKEN not in row
    account = db.scalars(select(GithubAccount)).one()
    assert decrypt(account.access_token) == ACCESS_TOKEN
    assert account.refresh_token is not None
    assert decrypt(account.refresh_token) == REFRESH_TOKEN
    assert account.github_user_id == 5_000_000_000
    assert account.token_expires_at is not None
    lifetime = account.token_expires_at - datetime.now(UTC)
    assert timedelta(hours=7, minutes=55) < lifetime <= timedelta(hours=8)


def test_secrets_are_never_sent_in_urls(
    client: TestClient, github: FakeGithub, logged_in: str
) -> None:
    finish(client, code="fake-code", state=start(client))

    exchange, profile = github.requests
    assert exchange.method == "POST"
    assert exchange.url.query == b""
    assert b"fake-code" in exchange.content
    assert profile.headers["authorization"] == f"Bearer {ACCESS_TOKEN}"
    assert profile.url.query == b""


def test_non_expiring_token_is_accepted(
    client: TestClient, db: Session, github: FakeGithub, logged_in: str
) -> None:
    github.token_response = {"access_token": ACCESS_TOKEN}

    finish(client, code="fake-code", state=start(client))

    account = db.scalars(select(GithubAccount)).one()
    assert account.refresh_token is None
    assert account.token_expires_at is None


def test_unknown_state_is_rejected(client: TestClient, github: FakeGithub, logged_in: str) -> None:
    location = finish(client, code="fake-code", state="made-up")

    assert location == f"{SETTINGS_URL}?github=failed"
    assert github.requests == []


def test_state_works_only_once(client: TestClient, github: FakeGithub, logged_in: str) -> None:
    state = start(client)
    finish(client, code="fake-code", state=state)

    assert finish(client, code="fake-code", state=state) == f"{SETTINGS_URL}?github=failed"


def test_state_from_another_user_is_rejected(
    client: TestClient, github: FakeGithub, outbox: Outbox, logged_in: str
) -> None:
    state = start(client)
    other = f"{uuid4().hex}@example.com"
    verify(client, other, sign_up(client, outbox, other))
    log_in(client, other)

    assert finish(client, code="fake-code", state=state) == f"{SETTINGS_URL}?github=failed"
    assert github.requests == []


def test_cancelling_on_github_is_reported(
    client: TestClient, github: FakeGithub, logged_in: str
) -> None:
    location = finish(client, error="access_denied", state=start(client))

    assert location == f"{SETTINGS_URL}?github=cancelled"
    assert client.get("/github").json()["username"] is None


@pytest.mark.parametrize("status, body", [(200, {"error": "bad_verification_code"}), (500, {})])
def test_github_errors_are_reported(
    client: TestClient,
    github: FakeGithub,
    logged_in: str,
    status: int,
    body: dict[str, object],
) -> None:
    github.status, github.token_response = status, body

    assert finish(client, code="bad", state=start(client)) == f"{SETTINGS_URL}?github=failed"
    assert client.get("/github").json()["username"] is None


def test_reconnecting_updates_the_same_row(
    client: TestClient, db: Session, github: FakeGithub, logged_in: str
) -> None:
    finish(client, code="fake-code", state=start(client))
    github.user = {"id": 5_000_000_000, "login": "octo-renamed", "followers": 0}
    finish(client, code="fake-code", state=start(client))

    assert db.scalars(select(GithubAccount.username)).all() == ["octo-renamed"]


def test_github_account_can_only_belong_to_one_user(
    client: TestClient, github: FakeGithub, outbox: Outbox, logged_in: str
) -> None:
    finish(client, code="fake-code", state=start(client))
    other = f"{uuid4().hex}@example.com"
    verify(client, other, sign_up(client, outbox, other))
    log_in(client, other)

    assert finish(client, code="fake-code", state=start(client)) == f"{SETTINGS_URL}?github=taken"
    assert client.get("/github").json()["username"] is None


def test_logged_out_visitors_are_refused(client: TestClient, github: FakeGithub) -> None:
    assert client.get("/github").status_code == 401
    assert finish(client, code="fake-code", state="x") == f"{settings.frontend_url}/login"
    assert github.requests == []


@pytest.mark.parametrize("path", ["/github/connect", "/github/install"])
def test_links_with_an_ended_session_go_back_to_the_site(client: TestClient, path: str) -> None:
    response = client.get(path, follow_redirects=False)

    assert response.status_code == 303
    assert response.headers["location"] == f"{SETTINGS_URL}/github"


def test_another_github_account_is_refused(
    client: TestClient, github: FakeGithub, logged_in: str
) -> None:
    finish(client, code="fake-code", state=start(client))
    github.user = {"id": 6_000_000_000, "login": "someone-else", "followers": 0}
    location = finish(client, code="fake-code", state=start(client))

    assert location == f"{SETTINGS_URL}?github=different"
    assert client.get("/github").json()["username"] == "octo-test"

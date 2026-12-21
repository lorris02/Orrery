import base64
import json
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import GithubAccount, Repo, User
from app.services import github as github_service
from tests.fake_github import FakeGithub, connect
from tests.helpers import Outbox, log_in, sign_up, verify


def count(db: Session, model: type[GithubAccount] | type[Repo] | type[User]) -> int:
    return db.scalar(select(func.count()).select_from(model)) or 0


def test_disconnecting_deletes_all_github_rows(
    client: TestClient, db: Session, github: FakeGithub, logged_in: str
) -> None:
    connect(client)
    assert (count(db, GithubAccount), count(db, Repo)) == (1, 2)

    assert client.delete("/github").status_code == 204

    assert (count(db, GithubAccount), count(db, Repo)) == (0, 0)
    assert client.get("/github").json() == {"username": None}
    assert client.get("/repos").json() == {"import_status": "idle", "repos": []}
    assert client.get("/auth/me").json()["email"] == logged_in


def test_disconnecting_revokes_access_on_github(
    client: TestClient, github: FakeGithub, logged_in: str
) -> None:
    connect(client)
    client.delete("/github")

    request = github.requests[-1]
    assert request.method == "DELETE"
    assert request.url.path == f"/applications/{settings.github_client_id}/grant"
    assert json.loads(request.content) == {"access_token": "fake-access-1"}
    login = f"{settings.github_client_id}:{settings.github_client_secret.get_secret_value()}"
    assert request.headers["authorization"] == f"Basic {base64.b64encode(login.encode()).decode()}"


@pytest.mark.parametrize("status", [404, 500])
def test_data_is_deleted_even_if_github_fails(
    client: TestClient, db: Session, github: FakeGithub, logged_in: str, status: int
) -> None:
    connect(client)
    github.revoke_status = status

    assert client.delete("/github").status_code == 204
    assert count(db, GithubAccount) == 0


def test_other_users_keep_their_data(
    client: TestClient, db: Session, github: FakeGithub, outbox: Outbox, logged_in: str
) -> None:
    connect(client)
    other = f"{uuid4().hex}@example.com"
    verify(client, other, sign_up(client, outbox, other))
    log_in(client, other)

    assert client.delete("/github").status_code == 204
    assert (count(db, GithubAccount), count(db, Repo)) == (1, 2)


def test_can_connect_again(client: TestClient, github: FakeGithub, logged_in: str) -> None:
    connect(client)
    client.delete("/github")
    connect(client)

    assert len(client.get("/repos").json()["repos"]) == 2


def test_disconnecting_during_an_import_leaves_nothing_behind(
    client: TestClient,
    db: Session,
    github: FakeGithub,
    logged_in: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    connect(client)
    get_readme = github_service.get_readme
    disconnected = False

    def disconnect_first(*args: object) -> str | None:
        nonlocal disconnected
        if not disconnected:
            disconnected = True
            assert client.delete("/github").status_code == 204
        return get_readme(*args)  # type: ignore[arg-type]

    monkeypatch.setattr("app.services.github.get_readme", disconnect_first)
    client.post("/repos/import")

    assert disconnected
    assert (count(db, GithubAccount), count(db, Repo)) == (0, 0)
    assert client.get("/repos").json() == {"import_status": "idle", "repos": []}


def test_logged_out_visitors_are_refused(client: TestClient) -> None:
    assert client.delete("/github").status_code == 401

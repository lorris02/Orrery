from datetime import UTC, datetime
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from httpx2 import Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import Base
from app.models import GithubAccount, RepoEvent, User
from app.services.checks import check_account
from app.services.traffic import save_account_traffic
from tests.fake_github import FakeGithub, connect, repo_json
from tests.helpers import PASSWORD, Outbox, log_in, sign_up, verify


def delete_account(client: TestClient, password: str = PASSWORD) -> Response:
    return client.request("DELETE", "/account", json={"password": password})


def rows(db: Session) -> dict[str, int]:
    return {
        name: db.scalar(select(func.count()).select_from(table)) or 0
        for name, table in Base.metadata.tables.items()
    }


def fill_every_table(client: TestClient, db: Session, github: FakeGithub) -> None:
    github.followers = ["ann"]
    day = {"timestamp": datetime.now(UTC).isoformat(), "count": 1, "uniques": 1}
    github.traffic = {
        "popular/views": {"views": [day]},
        "popular/popular/referrers": [{"referrer": "google.com", "count": 1, "uniques": 1}],
    }
    connect(client)
    account = db.scalars(select(GithubAccount)).one()
    check_account(db, account.id)
    github.followers = ["ann", "bob"]
    github.repos = [repo_json(1, "small", stargazers_count=7), github.repos[1]]
    check_account(db, account.id)
    save_account_traffic(db, account.id)


def test_every_row_is_deleted(
    client: TestClient, db: Session, github: FakeGithub, logged_in: str
) -> None:
    fill_every_table(client, db, github)
    before = rows(db)
    assert min(before.values()) > 0, before

    assert delete_account(client).status_code == 204

    after = rows(db)
    assert max(after.values()) == 0, after
    assert github.requests[-1].method == "DELETE"


def test_user_is_logged_out_and_can_not_log_in(client: TestClient, logged_in: str) -> None:
    delete_account(client)

    assert client.get("/auth/me").status_code == 401
    assert log_in(client, logged_in).status_code == 401


def test_same_email_can_sign_up_again(client: TestClient, outbox: Outbox, logged_in: str) -> None:
    delete_account(client)
    sign_up(client, outbox, logged_in)


def test_wrong_password_deletes_nothing(client: TestClient, db: Session, logged_in: str) -> None:
    assert delete_account(client, "wrong-fake-password").status_code == 403
    assert client.get("/auth/me").status_code == 200


def test_password_attempts_are_limited(client: TestClient, logged_in: str) -> None:
    for _ in range(5):
        assert delete_account(client, "wrong-fake-password").status_code == 403

    assert delete_account(client).status_code == 429


def test_other_users_keep_everything(
    client: TestClient, db: Session, github: FakeGithub, outbox: Outbox, logged_in: str
) -> None:
    fill_every_table(client, db, github)
    before = rows(db)
    other = f"{uuid4().hex}@example.com"
    verify(client, other, sign_up(client, outbox, other))
    log_in(client, other)

    assert delete_account(client).status_code == 204
    assert rows(db) == before
    assert db.scalars(select(User.email)).all() == [logged_in]
    assert db.scalar(select(func.count()).select_from(RepoEvent)) == 1


@pytest.mark.parametrize("github_status", [500])
def test_account_is_deleted_even_if_github_fails(
    client: TestClient, db: Session, github: FakeGithub, logged_in: str, github_status: int
) -> None:
    connect(client)
    github.revoke_status = github_status

    assert delete_account(client).status_code == 204
    assert max(rows(db).values()) == 0


def test_login_is_required(client: TestClient) -> None:
    assert delete_account(client).status_code == 401

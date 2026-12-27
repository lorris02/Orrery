from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import (
    Email,
    FollowerEvent,
    GithubAccount,
    Notification,
    Repo,
    TrafficDaily,
    User,
)
from app.redis_client import redis_client
from app.security import decrypt
from app.services import github as github_service
from app.services.alerts import send_digest
from tests.fake_github import FakeGithub, connect
from tests.helpers import Delivered, Outbox, finish, log_in, sign_up, start, verify

TODAY = datetime.now(UTC).date()


@pytest.fixture
def old_user(client: TestClient, db: Session, github: FakeGithub, logged_in: str) -> str:
    connect(client)
    account = db.scalars(select(GithubAccount)).one()
    repo = db.scalars(select(Repo).where(Repo.name == "popular")).one()
    for age in (0, 13, 14, 40):
        db.add(
            TrafficDaily(
                repo_id=repo.id,
                date=TODAY - timedelta(days=age),
                views=5,
                unique_views=2,
                clones=1,
                unique_clones=1,
            )
        )
    db.add(
        FollowerEvent(
            github_account_id=account.id,
            type="follow",
            actor_login="ann",
            actor_github_id=7,
            detected_at=datetime.now(UTC) - timedelta(days=3),
        )
    )
    db.add(
        Notification(
            user_id=account.user_id, type="follow", data={"amount": 1}, created_at=datetime.now(UTC)
        )
    )
    db.commit()
    return logged_in


@pytest.fixture
def new_user(client: TestClient, outbox: Outbox, old_user: str) -> str:
    email = f"{uuid4().hex}@example.com"
    verify(client, email, sign_up(client, outbox, email))
    log_in(client, email)
    return email


def sign_in_to_github(client: TestClient) -> None:
    location = finish(client, code="fake-code", state=start(client))
    assert location == f"{settings.frontend_url}/settings?github=taken"


def owner(db: Session) -> str:
    query = select(User.email).join(GithubAccount, GithubAccount.user_id == User.id)
    return db.scalars(query).one()


SAVED = {
    "username": "octo-test",
    "repos": 2,
    "days": 4,
    "days_only_here": 2,
    "first_day": (TODAY - timedelta(days=40)).isoformat(),
    "changes": 1,
}


def test_nothing_moves_without_a_confirmation(
    client: TestClient, db: Session, new_user: str, old_user: str
) -> None:
    sign_in_to_github(client)

    assert client.get("/github/move").json() == SAVED
    assert owner(db) == old_user
    assert client.get("/github").json()["username"] is None


def test_move_takes_the_history_along(
    client: TestClient, db: Session, github: FakeGithub, new_user: str
) -> None:
    before = db.scalars(select(GithubAccount.id)).one()
    sign_in_to_github(client)

    assert client.post("/github/move").status_code == 204

    assert owner(db) == new_user
    assert db.scalars(select(GithubAccount.id)).one() == before
    assert client.get("/github/saved").json() == SAVED
    assert len(client.get("/repos").json()["repos"]) == 2
    assert client.get("/notifications").json()["notifications"][0]["type"] == "follow"


def test_old_user_is_told_and_has_nothing_left(
    client: TestClient, delivered: Delivered, old_user: str, new_user: str
) -> None:
    sign_in_to_github(client)
    client.post("/github/move")

    told = [args for args in delivered if args[0] == old_user][-1]
    assert told[1] == "Your GitHub was moved to another Orrery account"
    assert "octo-test" in told[2]
    assert new_user not in told[2]
    log_in(client, old_user)
    assert client.get("/github").json()["username"] is None
    assert client.get("/repos").json()["repos"] == []
    assert client.get("/notifications").json()["notifications"] == []


def test_new_tokens_are_used_and_tracking_starts_again(
    client: TestClient, db: Session, github: FakeGithub, new_user: str
) -> None:
    account = db.scalars(select(GithubAccount)).one()
    account.access_token = "unreadable"
    account.access_lost_at = datetime.now(UTC)
    db.commit()
    sign_in_to_github(client)
    client.post("/github/move")

    db.refresh(account)
    assert decrypt(account.access_token) == "fake-access-1"
    assert account.access_lost_at is None


def test_waiting_tokens_are_unreadable_and_short_lived(
    client: TestClient, db: Session, new_user: str
) -> None:
    sign_in_to_github(client)
    user_id = db.scalars(select(User.id).where(User.email == new_user)).one()
    key = f"{github_service.OFFER_KEY}:{user_id}"

    assert "fake-access" not in (redis_client.get(key) or "fake-access")
    assert 590 < redis_client.ttl(key) <= 600


def test_a_move_works_once_and_only_after_signing_in(
    client: TestClient, db: Session, old_user: str, new_user: str
) -> None:
    assert client.get("/github/move").status_code == 404
    assert client.post("/github/move").status_code == 404
    sign_in_to_github(client)
    client.post("/github/move")

    assert client.post("/github/move").status_code == 404


def test_another_user_cannot_use_the_offer(
    client: TestClient, db: Session, outbox: Outbox, old_user: str, new_user: str
) -> None:
    sign_in_to_github(client)
    third = f"{uuid4().hex}@example.com"
    verify(client, third, sign_up(client, outbox, third))
    log_in(client, third)

    assert client.get("/github/move").status_code == 404
    assert client.post("/github/move").status_code == 404
    assert owner(db) == old_user


def test_offer_ends_when_the_other_user_disconnects(
    client: TestClient, db: Session, old_user: str, new_user: str
) -> None:
    sign_in_to_github(client)
    log_in(client, old_user)
    client.delete("/github")
    log_in(client, new_user)

    assert client.get("/github/move").status_code == 404
    assert client.post("/github/move").status_code == 404
    assert db.scalar(select(func.count()).select_from(GithubAccount)) == 0


def test_a_user_with_another_github_account_cannot_move_one(
    client: TestClient, db: Session, github: FakeGithub, old_user: str, new_user: str
) -> None:
    sign_in_to_github(client)
    github.user_id = 6_000_000_000
    connect(client)

    assert client.post("/github/move").status_code == 404
    assert db.scalar(select(func.count()).select_from(GithubAccount)) == 2


@pytest.mark.parametrize("mode", ["instant", "daily"])
def test_old_changes_are_not_reported_again(
    client: TestClient, db: Session, outbox: Outbox, new_user: str, mode: str
) -> None:
    client.patch("/settings/notifications", json={"in_app_mode": mode})
    sign_in_to_github(client)
    client.post("/github/move")
    user_id = db.scalars(select(User.id).where(User.email == new_user)).one()
    outbox.clear()
    send_digest(db, user_id)

    assert [subject for to, subject, _ in outbox if to == new_user] == []
    types = [item["type"] for item in client.get("/notifications").json()["notifications"]]
    assert types == ["follow"]


def test_waiting_alerts_of_the_old_user_are_dropped(
    client: TestClient, db: Session, old_user: str, new_user: str
) -> None:
    old_id = db.scalars(select(GithubAccount.user_id)).one()
    later = datetime.now(UTC) + timedelta(hours=1)
    db.add(Email(user_id=old_id, kind="alert", subject="x", next_try_at=later, created_at=later))
    db.commit()
    sign_in_to_github(client)
    client.post("/github/move")

    kinds = db.scalars(select(Email.kind).where(Email.user_id == old_id, Email.subject == "x"))
    assert kinds.all() == []


def test_saved_history_of_an_empty_account(
    client: TestClient, github: FakeGithub, logged_in: str
) -> None:
    assert client.get("/github/saved").status_code == 404
    connect(client)

    saved = client.get("/github/saved").json()
    assert (saved["days"], saved["first_day"], saved["changes"]) == (0, None, 0)


@pytest.mark.parametrize("method, path", [("GET", "saved"), ("GET", "move"), ("POST", "move")])
def test_logged_out_visitors_are_refused(client: TestClient, method: str, path: str) -> None:
    assert client.request(method, f"/github/{path}").status_code == 401

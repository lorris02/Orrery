from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import GithubAccount, Notification, Repo
from app.services.checks import check_account
from tests.fake_github import FakeGithub, connect, repo_json
from tests.helpers import Outbox, log_in, sign_up, verify


@pytest.fixture
def account(client: TestClient, db: Session, github: FakeGithub, logged_in: str) -> GithubAccount:
    github.followers = ["ann", "bob"]
    connect(client)
    account = db.scalars(select(GithubAccount)).one()
    check_account(db, account.id)
    return account


@pytest.fixture
def new_follow(db: Session, github: FakeGithub, account: GithubAccount) -> None:
    github.followers.append("cat")
    check_account(db, account.id)


def test_nothing_to_show_at_first(client: TestClient, account: GithubAccount) -> None:
    response = client.get("/notifications")

    assert response.status_code == 200
    assert response.json() == {"unread_count": 0, "has_more": False, "notifications": []}


def test_new_follow_appears_unread(client: TestClient, new_follow: None) -> None:
    body = client.get("/notifications").json()

    assert body["unread_count"] == 1
    [item] = body["notifications"]
    assert item["type"] == "follow"
    assert (item["data"]["logins"], item["data"]["amount"]) == (["cat"], 1)
    assert item["read_at"] is None


def test_every_repo_creates_a_notification(
    client: TestClient, db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    github.repos = [
        repo_json(1, "small", stargazers_count=0),
        repo_json(9_000_000_000, "popular", stargazers_count=42),
    ]
    check_account(db, account.id)
    popular = db.scalars(select(Repo).where(Repo.name == "popular")).one()

    items = client.get("/notifications").json()["notifications"]
    found = {item["type"]: item["data"] for item in items}
    assert set(found) == {"star", "unstar"}
    assert found["star"] == {"logins": [], "repo_id": popular.id, "repo": "popular", "amount": 2}
    assert (found["unstar"]["repo"], found["unstar"]["amount"]) == ("small", 1)


def test_newest_first_and_limited(
    client: TestClient, db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    now = datetime.now(UTC)
    db.add_all(
        Notification(
            user_id=account.user_id,
            type="follow",
            data={"logins": [login], "amount": 1},
            created_at=now - timedelta(days=days),
        )
        for days, login in ((2, "cat"), (1, "dan"), (0, "eve"))
    )
    db.commit()

    body = client.get("/notifications", params={"limit": 2}).json()
    assert [item["data"]["logins"] for item in body["notifications"]] == [["eve"], ["dan"]]
    assert (body["unread_count"], body["has_more"]) == (3, True)
    assert client.get("/notifications", params={"limit": 3}).json()["has_more"] is False


@pytest.mark.parametrize("limit", [0, 501])
def test_limit_out_of_range_is_rejected(client: TestClient, logged_in: str, limit: int) -> None:
    assert client.get("/notifications", params={"limit": limit}).status_code == 422


def test_mark_as_read(client: TestClient, new_follow: None) -> None:
    [item] = client.get("/notifications").json()["notifications"]
    first = client.patch(f"/notifications/{item['id']}")
    second = client.patch(f"/notifications/{item['id']}")

    assert first.status_code == 200
    assert first.json()["read_at"] is not None
    assert second.json() == first.json()
    body = client.get("/notifications").json()
    assert body["unread_count"] == 0
    assert body["notifications"] == [first.json()]


def test_mark_as_unread_again(client: TestClient, new_follow: None) -> None:
    [item] = client.get("/notifications").json()["notifications"]
    address = f"/notifications/{item['id']}"
    client.patch(address, json={"read": True})
    undone = client.patch(address, json={"read": False})

    assert undone.status_code == 200
    assert undone.json()["read_at"] is None
    assert client.get("/notifications").json()["unread_count"] == 1
    assert client.patch(address, json={"read": "maybe"}).status_code == 422
    assert client.patch(address, json={"seen": False}).status_code == 422


def test_other_users_notifications_are_hidden(
    client: TestClient, outbox: Outbox, new_follow: None
) -> None:
    [item] = client.get("/notifications").json()["notifications"]
    other = f"{uuid4().hex}@example.com"
    verify(client, other, sign_up(client, outbox, other))
    log_in(client, other)

    assert client.get("/notifications").json()["notifications"] == []
    assert client.patch(f"/notifications/{item['id']}").status_code == 404


def test_login_is_required(client: TestClient) -> None:
    assert client.get("/notifications").status_code == 401
    assert client.patch("/notifications/1").status_code == 401


def test_disconnecting_deletes_notifications(
    client: TestClient, db: Session, new_follow: None
) -> None:
    client.delete("/github")

    assert db.scalar(select(func.count()).select_from(Notification)) == 0

from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import FollowerEvent, GithubAccount, Notification, Repo, TrafficDaily
from app.services.checks import check_account
from tests.fake_github import FakeGithub, connect

PROFILE = {
    "name": "Octo Test",
    "bio": "Small tools",
    "location": "Lagos",
    "company": "@example",
    "blog": "octo.example.com",
    "created_at": "2019-03-04T10:00:00Z",
}
ANN = 5_000_000_001


@pytest.fixture
def account(client: TestClient, db: Session, github: FakeGithub, logged_in: str) -> GithubAccount:
    github.profile = dict(PROFILE)
    connect(client)
    return db.scalars(select(GithubAccount)).one()


def test_connecting_saves_the_profile(client: TestClient, account: GithubAccount) -> None:
    body = client.get("/github").json()

    assert body["name"] == "Octo Test"
    assert body["bio"] == "Small tools"
    assert body["location"] == "Lagos"
    assert body["company"] == "@example"
    assert body["website"] == "https://octo.example.com"
    assert datetime.fromisoformat(body["github_created_at"]) == datetime(2019, 3, 4, 10, tzinfo=UTC)
    assert body["avatar_url"] == "https://avatars.githubusercontent.com/u/5000000000?v=4"
    assert body["checked_at"] is not None


def test_check_refreshes_the_profile_without_extra_requests(
    client: TestClient, db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    github.profile |= {"name": "New Name", "location": None, "bio": "  "}
    github.requests.clear()
    check_account(db, account.id)

    body = client.get("/github").json()
    assert (body["name"], body["location"], body["bio"]) == ("New Name", None, None)
    assert [request.url.path for request in github.requests].count("/user") == 1


@pytest.mark.parametrize(
    "blog, website",
    [
        ("http://example.com/me", "http://example.com/me"),
        ("HTTPS://example.com", "HTTPS://example.com"),
        ("javascript:alert(1)", None),
        ("mailto:someone", None),
        ("https://[broken", None),
        ("", None),
        (None, None),
    ],
)
def test_only_web_links_are_kept(
    client: TestClient,
    db: Session,
    github: FakeGithub,
    account: GithubAccount,
    blog: str | None,
    website: str | None,
) -> None:
    github.profile["blog"] = blog
    check_account(db, account.id)

    assert client.get("/github").json()["website"] == website


def test_nothing_is_returned_before_connecting(client: TestClient, logged_in: str) -> None:
    body = client.get("/github").json()

    assert body["username"] is None
    assert body["avatar_url"] is None


def test_notifications_carry_follower_avatars(
    client: TestClient, db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    check_account(db, account.id)
    github.followers, github.follower_ids = ["ann"], {"ann": ANN}
    check_account(db, account.id)

    [item] = client.get("/notifications").json()["notifications"]
    assert item["avatars"] == {"ann": f"https://avatars.githubusercontent.com/u/{ANN}?v=4"}
    assert client.patch(f"/notifications/{item['id']}").json()["avatars"] == item["avatars"]


def test_summary_carries_avatars_of_known_people_only(
    client: TestClient, db: Session, account: GithubAccount
) -> None:
    now = datetime.now(UTC)
    db.add_all(
        FollowerEvent(
            github_account_id=account.id,
            type="follow",
            actor_login=login,
            actor_github_id=person,
            detected_at=now,
        )
        for login, person in (("ann", ANN), ("old", None))
    )
    changes = [{"type": "follow", "logins": ["ann", "old"], "amount": 2}]
    db.add(
        Notification(
            user_id=account.user_id, type="summary", data={"changes": changes}, created_at=now
        )
    )
    db.commit()

    [item] = client.get("/notifications").json()["notifications"]
    assert set(item["avatars"]) == {"ann"}


def test_repo_list_shows_saved_views_of_90_days(
    client: TestClient, db: Session, account: GithubAccount
) -> None:
    popular = db.scalars(select(Repo).where(Repo.name == "popular")).one()
    today = datetime.now(UTC).date()
    db.add_all(
        TrafficDaily(
            repo_id=popular.id,
            date=today - timedelta(days=days),
            views=views,
            unique_views=0,
            clones=0,
            unique_clones=0,
        )
        for days, views in ((0, 5), (89, 7), (90, 100))
    )
    db.commit()

    repos = client.get("/repos").json()["repos"]
    assert {repo["name"]: repo["views"] for repo in repos} == {"popular": 12, "small": None}

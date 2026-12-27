from datetime import UTC, date, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models import (
    FollowerCount,
    FollowerEvent,
    GithubAccount,
    Repo,
    RepoEvent,
    TrafficDaily,
    TrafficReferrer,
)
from tests.fake_github import FakeGithub, connect
from tests.helpers import Outbox, log_in, sign_up, verify


def ago(days: int) -> date:
    return datetime.now(UTC).date() - timedelta(days=days)


def noon(days: int) -> datetime:
    return datetime(ago(days).year, ago(days).month, ago(days).day, 0, 0, 1, tzinfo=UTC)


@pytest.fixture
def account(client: TestClient, db: Session, github: FakeGithub, logged_in: str) -> GithubAccount:
    connect(client)
    # Connecting saves a count for today. These tests add their own.
    db.execute(delete(FollowerCount))
    db.commit()
    return db.scalars(select(GithubAccount)).one()


@pytest.fixture
def popular(db: Session, account: GithubAccount) -> Repo:
    return db.scalars(select(Repo).where(Repo.name == "popular")).one()


def add_traffic(db: Session, repo: Repo, days: int, views: int, clones: int) -> None:
    db.add(
        TrafficDaily(
            repo_id=repo.id,
            date=ago(days),
            views=views,
            unique_views=1,
            clones=clones,
            unique_clones=2,
        )
    )
    db.commit()


def test_star_history_is_rebuilt_from_events(
    client: TestClient, db: Session, popular: Repo
) -> None:
    popular.added_at = noon(3)
    db.add_all(
        [
            RepoEvent(repo_id=popular.id, type="star", amount=5, happened_at=noon(2)),
            RepoEvent(repo_id=popular.id, type="unstar", amount=2, happened_at=noon(0)),
        ]
    )
    db.commit()

    response = client.get(f"/repos/{popular.id}/stars/history")
    assert response.status_code == 200
    assert response.json() == [
        {"date": ago(3).isoformat(), "count": 37},
        {"date": ago(2).isoformat(), "count": 42},
        {"date": ago(1).isoformat(), "count": 42},
        {"date": ago(0).isoformat(), "count": 40},
    ]


def test_follower_history(client: TestClient, db: Session, account: GithubAccount) -> None:
    db.add_all(
        FollowerCount(github_account_id=account.id, date=ago(days), count=count)
        for days, count in [(0, 9), (5, 4), (400, 1)]
    )
    db.commit()

    assert client.get("/followers/history").json() == [
        {"date": ago(400).isoformat(), "count": 1},
        {"date": ago(5).isoformat(), "count": 4},
        {"date": ago(0).isoformat(), "count": 9},
    ]


def test_traffic_goes_back_further_than_github(
    client: TestClient, db: Session, popular: Repo
) -> None:
    add_traffic(db, popular, 60, views=7, clones=3)
    add_traffic(db, popular, 1, views=10, clones=4)
    db.add_all(
        TrafficReferrer(repo_id=popular.id, date=ago(days), referrer=name, count=count, uniques=1)
        for days, name, count in [(2, "old.com", 9), (1, "linkedin.com", 3), (1, "google.com", 8)]
    )
    db.commit()

    body = client.get(f"/repos/{popular.id}/traffic").json()
    assert [(day["date"], day["views"], day["clones"]) for day in body["days"]] == [
        (ago(60).isoformat(), 7, 3),
        (ago(1).isoformat(), 10, 4),
    ]
    assert body["days"][0]["unique_views"] == 1
    assert body["days"][0]["unique_clones"] == 2
    assert [item["referrer"] for item in body["referrers"]] == ["google.com", "linkedin.com"]


def test_traffic_range_can_be_chosen(client: TestClient, db: Session, popular: Repo) -> None:
    for days in (10, 5, 1):
        add_traffic(db, popular, days, views=days, clones=0)

    params = {"from": ago(5).isoformat(), "to": ago(2).isoformat()}
    body = client.get(f"/repos/{popular.id}/traffic", params=params).json()
    assert [day["views"] for day in body["days"]] == [5]


def test_traffic_range_must_be_in_order(client: TestClient, popular: Repo) -> None:
    params = {"from": ago(1).isoformat(), "to": ago(2).isoformat()}

    assert client.get(f"/repos/{popular.id}/traffic", params=params).status_code == 422


def test_dashboard_totals(
    client: TestClient, db: Session, account: GithubAccount, popular: Repo
) -> None:
    small = db.scalars(select(Repo).where(Repo.name == "small")).one()
    db.add_all(
        FollowerCount(github_account_id=account.id, date=ago(days), count=count)
        for days, count in [(0, 9), (5, 4)]
    )
    db.add_all(
        FollowerEvent(
            github_account_id=account.id,
            type=kind,
            actor_login=f"user-{days}",
            detected_at=noon(days),
        )
        for kind, days in [("follow", 1), ("follow", 2), ("unfollow", 3), ("follow", 30)]
    )
    db.add_all(
        RepoEvent(repo_id=repo.id, type=kind, amount=amount, happened_at=noon(days))
        for repo, kind, amount, days in [
            (small, "star", 3, 1),
            (popular, "unstar", 1, 2),
            (popular, "star", 9, 30),
        ]
    )
    add_traffic(db, small, 1, views=2, clones=20)
    add_traffic(db, popular, 1, views=5, clones=50)
    add_traffic(db, popular, 20, views=100, clones=100)
    add_traffic(db, popular, 89, views=30, clones=3)
    add_traffic(db, popular, 90, views=1000, clones=1000)

    body = client.get("/dashboard/summary").json()
    assert body.pop("updated_at") is not None
    assert body == {
        "connected": True,
        "needs_reconnect": False,
        "followers": 9,
        "followers_change": 1,
        "repos": 2,
        "stars": 41,
        "stars_change": 2,
        "forks": 4,
        "views": 7,
        "clones": 70,
        "traffic": [
            {"date": ago(89).isoformat(), "views": 30, "clones": 3},
            {"date": ago(20).isoformat(), "views": 100, "clones": 100},
            {"date": ago(1).isoformat(), "views": 7, "clones": 70},
        ],
    }


def test_last_14_days_are_the_days_github_still_has(
    client: TestClient, db: Session, popular: Repo
) -> None:
    add_traffic(db, popular, 13, views=5, clones=1)
    add_traffic(db, popular, 14, views=100, clones=100)
    db.commit()

    body = client.get("/dashboard/summary").json()
    assert (body["views"], body["clones"]) == (5, 1)


def test_dashboard_without_github(client: TestClient, logged_in: str) -> None:
    response = client.get("/dashboard/summary")

    assert response.status_code == 200
    body = response.json()
    assert body["connected"] is False
    assert (body["followers"], body["updated_at"], body["traffic"]) == (None, None, [])
    assert client.get("/followers/history").json() == []


def test_other_users_data_is_hidden(
    client: TestClient, db: Session, outbox: Outbox, account: GithubAccount, popular: Repo
) -> None:
    add_traffic(db, popular, 1, views=5, clones=5)
    db.add(FollowerCount(github_account_id=account.id, date=ago(0), count=9))
    db.commit()
    other = f"other-{account.id}@example.com"
    verify(client, other, sign_up(client, outbox, other))
    log_in(client, other)

    assert client.get(f"/repos/{popular.id}/stars/history").status_code == 404
    assert client.get(f"/repos/{popular.id}/traffic").status_code == 404
    assert client.get("/followers/history").json() == []
    assert client.get("/dashboard/summary").json()["repos"] == 0


@pytest.mark.parametrize(
    "path",
    ["/dashboard/summary", "/followers/history", "/repos/1/stars/history", "/repos/1/traffic"],
)
def test_login_is_required(client: TestClient, path: str) -> None:
    assert client.get(path).status_code == 401


def test_old_referrers_are_not_shown_as_current(
    client: TestClient, db: Session, popular: Repo
) -> None:
    db.execute(delete(TrafficDaily))
    db.execute(delete(TrafficReferrer))
    for days in (200, 20):
        referrer = TrafficReferrer(
            repo_id=popular.id, date=ago(days), referrer=f"{days}.example", count=5, uniques=5
        )
        db.add(referrer)
    add_traffic(db, popular, 6, 3, 1)
    add_traffic(db, popular, 20, 3, 1)
    add_traffic(db, popular, 200, 3, 1)
    db.commit()

    def shown(query: str = "") -> list[str]:
        answer = client.get(f"/repos/{popular.id}/traffic{query}").json()
        return [item["referrer"] for item in answer["referrers"]]

    assert shown() == []
    assert shown(f"?to={ago(20)}") == ["20.example"]
    assert shown(f"?to={ago(100)}") == ["200.example"]


def test_change_in_7_days_has_7_days(client: TestClient, db: Session, popular: Repo) -> None:
    for days in (6, 7):
        db.add(RepoEvent(repo_id=popular.id, type="star", amount=days, happened_at=noon(days)))
    db.commit()

    assert client.get("/dashboard/summary").json()["stars_change"] == 6

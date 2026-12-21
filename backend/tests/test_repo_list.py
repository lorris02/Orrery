from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Repo, TrafficDaily
from tests.fake_github import FakeGithub, connect, repo_json


def test_repo_list_shows_views_of_30_days(
    client: TestClient, db: Session, github: FakeGithub, logged_in: str
) -> None:
    connect(client)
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
        for days, views in ((0, 5), (2, 0), (29, 7), (30, 100))
    )
    db.commit()

    popular_item, small_item = client.get("/repos").json()["repos"]
    assert popular_item["daily_views"] == [7, *[None] * 26, 0, None, 5]
    assert small_item["daily_views"] == []


def test_repo_list_shows_the_last_push(
    client: TestClient, github: FakeGithub, logged_in: str
) -> None:
    github.repos = [
        repo_json(2, "pushed", pushed_at="2026-12-19T08:30:00Z"),
        repo_json(1, "empty", pushed_at=None),
    ]
    connect(client)

    pushed, empty = client.get("/repos").json()["repos"]
    assert datetime.fromisoformat(pushed["pushed_at"]) == datetime(2026, 12, 19, 8, 30, tzinfo=UTC)
    assert empty["pushed_at"] is None

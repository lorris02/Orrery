from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Repo, TrafficDaily
from tests.fake_github import FakeGithub, connect, repo_json
from tests.helpers import Outbox, log_in, sign_up, verify

DAY = "2026-12-10"


@pytest.fixture
def traffic(client: TestClient, db: Session, github: FakeGithub, logged_in: str) -> dict[str, int]:
    github.repos = [repo_json(n, name) for n, name in enumerate(("few", "many", "none", "cloned"))]
    connect(client)
    ids = {repo.name: repo.id for repo in db.scalars(select(Repo))}
    for name, day, views, clones in (
        ("few", 10, 31, 4),
        ("many", 10, 84, 2),
        ("none", 10, 0, 0),
        ("cloned", 10, 0, 3),
        ("few", 11, 500, 0),
    ):
        db.add(
            TrafficDaily(
                repo_id=ids[name],
                date=date(2026, 12, day),
                views=views,
                unique_views=0,
                clones=clones,
                unique_clones=0,
            )
        )
    db.commit()
    return ids


def test_repos_with_traffic_on_a_day_highest_first(
    client: TestClient, traffic: dict[str, int]
) -> None:
    assert client.get(f"/dashboard/traffic/{DAY}").json() == {
        "date": DAY,
        "repos": [
            {"id": traffic["many"], "name": "many", "views": 84, "clones": 2},
            {"id": traffic["few"], "name": "few", "views": 31, "clones": 4},
            {"id": traffic["cloned"], "name": "cloned", "views": 0, "clones": 3},
        ],
    }


def test_day_without_traffic_is_empty(client: TestClient, traffic: dict[str, int]) -> None:
    assert client.get("/dashboard/traffic/2026-12-01").json()["repos"] == []


def test_unknown_day_is_refused(client: TestClient, logged_in: str) -> None:
    assert client.get("/dashboard/traffic/yesterday").status_code == 422


def test_other_users_traffic_is_hidden(
    client: TestClient, outbox: Outbox, traffic: dict[str, int]
) -> None:
    other = "other-day-traffic@example.com"
    verify(client, other, sign_up(client, outbox, other))
    log_in(client, other)

    assert client.get(f"/dashboard/traffic/{DAY}").json()["repos"] == []


def test_logged_out_visitors_are_refused(client: TestClient) -> None:
    assert client.get(f"/dashboard/traffic/{DAY}").status_code == 401

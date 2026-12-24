from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models import GithubAccount, ScheduledWork
from tests.fake_github import README, FakeGithub, connect, repo_json


@pytest.fixture
def connected(client: TestClient, github: FakeGithub, logged_in: str) -> None:
    github.followers = ["ann"]
    connect(client)


def refresh(client: TestClient) -> dict[str, object]:
    assert client.post("/repos/import").status_code == 202
    body: dict[str, object] = client.get("/repos/import").json()
    return body


def test_refresh_reports_what_changed(
    client: TestClient, github: FakeGithub, connected: None
) -> None:
    github.repos = [
        repo_json(1, "small", stargazers_count=2, forks_count=3),
        repo_json(9_000_000_000, "popular", stargazers_count=41),
    ]
    github.followers = ["ann", "bob"]

    assert refresh(client) == {"status": "idle", "changes": {"star": 2, "fork": 1, "follow": 1}}


def test_refresh_without_changes(client: TestClient, connected: None) -> None:
    assert refresh(client) == {"status": "idle", "changes": {}}


def test_earlier_changes_are_not_reported_again(
    client: TestClient, github: FakeGithub, connected: None
) -> None:
    github.repos = [repo_json(1, "small", stargazers_count=5)]
    refresh(client)

    assert refresh(client)["changes"] == {}


def test_refresh_also_reads_every_readme(
    client: TestClient, github: FakeGithub, connected: None
) -> None:
    github.readmes = {"small": README}
    refresh(client)
    repos = {repo["name"]: repo["id"] for repo in client.get("/repos").json()["repos"]}

    assert client.get(f"/repos/{repos['small']}").json()["readme_html"] == README
    assert client.get(f"/repos/{repos['popular']}").json()["readme_html"] is None


def test_failed_refresh_is_reported(
    client: TestClient, github: FakeGithub, connected: None
) -> None:
    github.api_status = 500

    assert refresh(client)["status"] == "failed"


def test_last_and_next_check_are_shown(client: TestClient, db: Session, connected: None) -> None:
    # Due at 40 minutes past, so the start at 17 minutes past the next hour does it.
    hour = datetime.now(UTC).replace(minute=0, second=0, microsecond=0)
    due_at = hour + timedelta(hours=2, minutes=40)
    db.execute(update(ScheduledWork).where(ScheduledWork.kind == "check").values(due_at=due_at))
    refresh(client)

    body = client.get("/github").json()
    assert datetime.now(UTC) - datetime.fromisoformat(body["checked_at"]) < timedelta(minutes=1)
    assert datetime.fromisoformat(body["next_check_at"]) == hour + timedelta(hours=3, minutes=17)


def test_no_next_check_when_access_is_lost(
    client: TestClient, db: Session, connected: None
) -> None:
    db.scalars(select(GithubAccount)).one().access_lost_at = datetime.now(UTC)
    db.commit()

    assert client.get("/github").json()["next_check_at"] is None


def test_logged_out_visitors_are_refused(client: TestClient) -> None:
    assert client.get("/repos/import").status_code == 401

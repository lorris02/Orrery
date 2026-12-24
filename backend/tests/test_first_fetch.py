from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.celery_app import HOURLY_MINUTE
from app.config import settings
from app.models import GithubAccount, ScheduledWork, TrafficDaily
from app.services import work
from tests.fake_github import FakeGithub, connect


@pytest.fixture
def traffic(github: FakeGithub) -> None:
    day = {"timestamp": datetime.now(UTC).isoformat(), "count": 1, "uniques": 1}
    github.traffic = {f"{name}/views": {"views": [day]} for name in ("small", "popular")}
    github.traffic_status = {"small": 403, "popular": 403}


def install(github: FakeGithub) -> None:
    github.installation = 77
    github.traffic_status = {}


def connection(client: TestClient) -> dict[str, object]:
    body: dict[str, object] = client.get("/github").json()
    return body


def saved_days(db: Session) -> int | None:
    return db.scalar(select(func.count()).select_from(TrafficDaily))


def plan(db: Session, kind: str, wait: timedelta) -> None:
    due_at = datetime.now(UTC) + wait
    db.execute(update(ScheduledWork).where(ScheduledWork.kind == kind).values(due_at=due_at))
    db.commit()


def test_installed_app_gets_its_traffic_at_once(
    client: TestClient,
    db: Session,
    github: FakeGithub,
    traffic: None,
    logged_in: str,
    queued: list[float | None],
) -> None:
    install(github)
    connect(client)

    assert queued[-1] is None
    assert connection(client)["first_fetch"] is True
    assert connection(client)["app_installed"] is True

    work.run_due()

    assert saved_days(db) == 2
    assert connection(client)["first_fetch"] is False


def test_installing_later_starts_the_traffic(
    client: TestClient,
    db: Session,
    github: FakeGithub,
    traffic: None,
    logged_in: str,
    queued: list[float | None],
) -> None:
    connect(client)
    plan(db, "traffic", timedelta())
    work.run_due()
    assert saved_days(db) == 0
    assert connection(client)["app_installed"] is False
    assert connection(client)["first_fetch"] is False

    install(github)
    queued.clear()
    back = client.get("/github/installed", follow_redirects=False)
    assert back.headers["location"] == f"{settings.frontend_url}/"
    assert queued == [None]
    assert connection(client)["first_fetch"] is True

    work.run_due()
    assert saved_days(db) == 2
    assert connection(client)["first_fetch"] is False


def test_hourly_check_notices_an_install(
    client: TestClient, db: Session, github: FakeGithub, traffic: None, logged_in: str
) -> None:
    connect(client)
    plan(db, "traffic", timedelta())
    work.run_due()
    install(github)
    plan(db, "check", timedelta())
    work.run_due()

    assert saved_days(db) == 2


def test_known_install_does_not_read_traffic_again(
    client: TestClient, db: Session, github: FakeGithub, traffic: None, logged_in: str
) -> None:
    install(github)
    connect(client)
    work.run_due()
    github.requests.clear()
    client.post("/repos/import")
    work.run_due()

    assert not [request for request in github.requests if "/traffic/" in request.url.path]


def test_return_from_an_install_without_state(
    client: TestClient, github: FakeGithub, logged_in: str
) -> None:
    connect(client)
    params = {"code": "fake-code", "installation_id": "77", "setup_action": "install"}
    back = client.get("/github/callback", params=params, follow_redirects=False)

    assert back.headers["location"] == f"{settings.frontend_url}/"


def test_return_from_an_install_needs_a_login(client: TestClient) -> None:
    back = client.get("/github/installed", follow_redirects=False)

    assert back.headers["location"] == f"{settings.frontend_url}/login"


def test_install_link(client: TestClient, logged_in: str, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "github_app_slug", "fake-app")
    link = client.get("/github/install", follow_redirects=False).headers["location"]

    assert link == "https://github.com/apps/fake-app/installations/new"


def test_fetch_that_keeps_failing_stops_counting_as_running(
    client: TestClient, db: Session, github: FakeGithub, traffic: None, logged_in: str
) -> None:
    install(github)
    connect(client)
    plan(db, "traffic", timedelta(hours=5))

    assert connection(client)["first_fetch"] is False


def test_nothing_is_planned_without_access(
    client: TestClient, db: Session, github: FakeGithub, logged_in: str
) -> None:
    connect(client)
    db.scalars(select(GithubAccount)).one().access_lost_at = datetime.now(UTC)
    db.commit()

    body = connection(client)
    assert (body["first_fetch"], body["next_traffic_at"], body["next_day_at"]) == (
        False,
        None,
        None,
    )


@pytest.mark.parametrize(
    ("due", "now", "expected"),
    [
        # The hourly start at 02:17 waits for work that is due soon after it.
        ("02:30", "01:00", "02:30"),
        ("14:07", "13:20", "14:17"),
        ("14:18", "13:20", "14:18"),
        ("14:40", "13:20", "15:17"),
        # Overdue work is done at the next start.
        ("12:00", "13:20", "14:17"),
    ],
)
def test_time_of_the_next_run(due: str, now: str, expected: str) -> None:
    def at(time: str) -> datetime:
        return datetime.fromisoformat(f"2026-12-24T{time}:00+00:00")

    assert work.expected_run(at(due), at(now)) == at(expected)


def test_live_schedule_uses_the_same_minute() -> None:
    workflows = Path(__file__).parents[2] / ".github" / "workflows"

    assert f'cron: "{HOURLY_MINUTE} * * * *"' in (workflows / "scheduled-jobs.yml").read_text()

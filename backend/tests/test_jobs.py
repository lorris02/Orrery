import pytest

from app import jobs, worker
from app.celery_app import celery_app
from app.redis_client import redis_client
from app.services import emails, work


@pytest.fixture(autouse=True)
def last_run_key(monkeypatch: pytest.MonkeyPatch) -> None:
    # The dev worker keeps its own key in the same Redis.
    monkeypatch.setattr(jobs, "LAST_RUN_KEY", "test:jobs:last_run")
    redis_client.delete("test:jobs:last_run")


def plan(
    monkeypatch: pytest.MonkeyPatch, *, work_in: float | None, emails_in: float | None
) -> None:
    monkeypatch.setattr(work, "run_due", lambda: work_in)
    monkeypatch.setattr(emails, "send_waiting", lambda: emails_in)


@pytest.mark.parametrize(
    ("work_in", "emails_in", "expected"),
    [
        (None, None, []),
        (0, None, [None]),
        (3000, 60, [60]),
        (30, 60, [30]),
        (3000, 40000, []),
    ],
)
def test_job_starts_itself_again_when_more_is_due_soon(
    monkeypatch: pytest.MonkeyPatch,
    queued: list[float | None],
    work_in: float | None,
    emails_in: float | None,
    expected: list[float | None],
) -> None:
    plan(monkeypatch, work_in=work_in, emails_in=emails_in)
    jobs.run_due_work.apply()

    assert queued == expected


def test_finished_job_is_remembered(monkeypatch: pytest.MonkeyPatch) -> None:
    plan(monkeypatch, work_in=None, emails_in=None)
    assert jobs.ran_recently() is False
    jobs.run_due_work.apply()

    assert jobs.ran_recently() is True
    assert 0 < redis_client.ttl("test:jobs:last_run") <= 3 * 60 * 60


def test_job_is_retried_three_times_when_the_database_is_down(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = 0

    def fail() -> None:
        nonlocal calls
        calls += 1
        raise ConnectionError

    monkeypatch.undo()
    monkeypatch.setattr(work, "run_due", fail)
    assert jobs.run_due_work.apply().failed()

    assert calls == 4


def test_every_scheduled_job_exists() -> None:
    schedule = celery_app.conf.beat_schedule

    assert {entry["task"] for entry in schedule.values()} == {
        jobs.heartbeat.name,
        jobs.run_due_work.name,
    }
    assert len(schedule["hourly-work"]["schedule"].minute) == 1
    assert len(schedule["hourly-work"]["schedule"].hour) == 24


def test_worker_module_is_importable() -> None:
    assert callable(worker.start) and callable(worker.stop)

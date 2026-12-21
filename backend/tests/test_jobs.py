import smtplib
from collections.abc import Callable
from typing import Any

import pytest
from fastapi.testclient import TestClient
from kombu.exceptions import OperationalError
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import jobs
from app.celery_app import celery_app
from app.models import User
from app.services import auth
from tests.helpers import PASSWORD

REAL_SEND_EMAIL = vars(auth)["send_email"]
EMAIL = ("to@example.com", "Hello", "Your code is 123456")


def failing_sender(failures: int, calls: list[tuple[str, ...]]) -> Callable[..., None]:
    def send(*args: str) -> None:
        calls.append(args)
        if len(calls) <= failures:
            raise smtplib.SMTPServerDisconnected

    return send


def test_failing_job_is_retried_three_times(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[str, ...]] = []
    monkeypatch.setattr("app.jobs.send_email", failing_sender(100, calls))

    result = jobs.send_email_job.apply(args=EMAIL)

    assert result.failed()
    assert calls == [EMAIL] * 4


def test_job_stops_retrying_once_it_works(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[str, ...]] = []
    monkeypatch.setattr("app.jobs.send_email", failing_sender(1, calls))

    result = jobs.send_email_job.apply(args=EMAIL)

    assert not result.failed()
    assert len(calls) == 2


def test_every_scheduled_job_exists() -> None:
    names = [entry["task"] for entry in celery_app.conf.beat_schedule.values()]

    assert jobs.heartbeat.name in names
    assert all(name in celery_app.tasks for name in names)


def test_queued_email_hides_its_content_from_logs(monkeypatch: pytest.MonkeyPatch) -> None:
    queued: list[dict[str, Any]] = []
    monkeypatch.setattr(jobs.send_email_job, "apply_async", lambda **kwargs: queued.append(kwargs))

    jobs.queue_email(*EMAIL)

    assert queued[0]["args"] == EMAIL
    assert "123456" not in queued[0]["argsrepr"]


def test_auth_emails_go_through_the_queue() -> None:
    assert REAL_SEND_EMAIL is jobs.queue_email


def test_signup_fails_cleanly_when_the_queue_is_down(
    client: TestClient, db: Session, monkeypatch: pytest.MonkeyPatch, email: str
) -> None:
    def fail(to: str, subject: str, body: str) -> None:
        raise OperationalError

    monkeypatch.setattr("app.services.auth.send_email", fail)
    response = client.post("/auth/signup", json={"email": email, "password": PASSWORD})

    assert response.status_code == 503
    assert db.scalar(select(func.count()).select_from(User)) == 0

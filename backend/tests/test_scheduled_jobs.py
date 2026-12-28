from base64 import b64encode
from collections.abc import Iterator
from typing import Any
from uuid import uuid4

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from kombu.exceptions import OperationalError
from pydantic import SecretStr

from app import jobs
from app.config import Settings, settings
from app.main import app
from app.redis_client import redis_client

SECRET = "fake-cron-secret-that-is-long-enough"
HEADERS = {"X-Cron-Secret": SECRET}


@pytest.fixture(autouse=True)
def cron_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "cron_secret", SecretStr(SECRET))


@pytest.fixture(autouse=True)
def own_backup_key(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    # Redis is shared with the running app, so the test keeps to its own key.
    key = f"test:{uuid4().hex}"
    monkeypatch.setattr(jobs, "LAST_BACKUP_KEY", key)
    yield
    redis_client.delete(key)


def test_right_secret_starts_the_work(client: TestClient, queued: list[float | None]) -> None:
    assert client.post("/jobs/run", headers=HEADERS).status_code == 202
    assert queued == [None]


@pytest.mark.parametrize("given", [None, "", "wrong", "é"])
def test_missing_or_wrong_secret_is_refused(
    client: TestClient, queued: list[float | None], given: str | None
) -> None:
    headers = {} if given is None else {b"X-Cron-Secret": given.encode()}

    assert client.post("/jobs/run", headers=headers).status_code == 401
    assert queued == []


@pytest.mark.parametrize("given", ["", SECRET])
def test_endpoint_is_closed_when_no_secret_is_set(
    client: TestClient,
    queued: list[float | None],
    monkeypatch: pytest.MonkeyPatch,
    given: str,
) -> None:
    monkeypatch.setattr(settings, "cron_secret", SecretStr(""))

    assert client.post("/jobs/run", headers={"X-Cron-Secret": given}).status_code == 401
    assert queued == []


def test_queue_outage_is_reported(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(countdown: float | None = None) -> None:
        raise OperationalError

    monkeypatch.setattr(jobs.run_due_work, "apply_async", fail)

    assert client.post("/jobs/run", headers=HEADERS).status_code == 503


@pytest.mark.parametrize(("ran", "status"), [(True, 200), (False, 503)])
def test_health_shows_whether_jobs_ran(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, ran: bool, status: int
) -> None:
    monkeypatch.setattr(jobs, "ran_recently", lambda: ran)

    assert client.get("/health/jobs").status_code == status
    assert client.head("/health/jobs").status_code == status


def test_health_shows_whether_a_backup_was_saved(client: TestClient) -> None:
    assert client.get("/health/backup").status_code == 503
    assert client.head("/health/backup").status_code == 503

    assert client.post("/jobs/backup-saved", headers=HEADERS).status_code == 204

    assert client.get("/health/backup").status_code == 200
    assert client.head("/health/backup").status_code == 200
    assert 48 * 3600 < redis_client.ttl(jobs.LAST_BACKUP_KEY) <= 50 * 3600


@pytest.mark.parametrize("given", ["", "wrong"])
def test_only_the_backup_can_say_it_was_saved(client: TestClient, given: str) -> None:
    response = client.post("/jobs/backup-saved", headers={"X-Cron-Secret": given})

    assert response.status_code == 401
    assert client.get("/health/backup").status_code == 503


@pytest.mark.parametrize("enabled", [True, False])
def test_worker_only_runs_in_the_api_when_asked(
    monkeypatch: pytest.MonkeyPatch, enabled: bool
) -> None:
    calls: list[str] = []
    monkeypatch.setattr(settings, "run_worker", enabled)
    monkeypatch.setattr("app.main.worker.start", lambda: calls.append("start"))
    monkeypatch.setattr("app.main.worker.stop", lambda: calls.append("stop"))

    with TestClient(app):
        assert calls == (["start"] if enabled else [])
    assert calls == (["start", "stop"] if enabled else [])


@pytest.mark.parametrize("scheme", ["postgres", "postgresql", "postgresql+psycopg"])
def test_database_url_can_be_pasted_as_the_host_shows_it(scheme: str) -> None:
    values: dict[str, Any] = {"database_url": f"{scheme}://u:p@db.example.com/app?sslmode=require"}

    assert (
        Settings(**values).database_url
        == "postgresql+psycopg://u:p@db.example.com/app?sslmode=require"
    )


def test_generated_encryption_key_works_in_standard_base64() -> None:
    key = b64encode(b"\xfb\xff" * 16).decode()
    values: dict[str, Any] = {"encryption_key": key}

    assert "+" in key and "/" in key
    Fernet(Settings(**values).encryption_key.get_secret_value())

from base64 import b64encode
from typing import Any

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from kombu.exceptions import OperationalError
from pydantic import SecretStr

from app import jobs
from app.config import Settings, settings
from app.main import app

SECRET = "fake-cron-secret-that-is-long-enough"
HEADERS = {"X-Cron-Secret": SECRET}
JOBS = {
    "hourly-checks": jobs.check_all_accounts,
    "daily-traffic": jobs.save_all_traffic,
    "daily-summaries": jobs.send_all_summaries,
    "weekly-summaries": jobs.send_all_weekly,
}


@pytest.fixture
def queued(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    names: list[str] = []
    for job in JOBS.values():
        monkeypatch.setattr(job, "delay", lambda name=job.name: names.append(name))
    monkeypatch.setattr(settings, "cron_secret", SecretStr(SECRET))
    return names


@pytest.mark.parametrize("name", JOBS)
def test_right_secret_queues_the_job(client: TestClient, queued: list[str], name: str) -> None:
    response = client.post(f"/jobs/{name}", headers=HEADERS)

    assert response.status_code == 202
    assert queued == [JOBS[name].name]


@pytest.mark.parametrize("headers", [{}, {"X-Cron-Secret": ""}, {"X-Cron-Secret": "wrong"}])
def test_missing_or_wrong_secret_is_refused(
    client: TestClient, queued: list[str], headers: dict[str, str]
) -> None:
    assert client.post("/jobs/hourly-checks", headers=headers).status_code == 401
    assert queued == []


def test_non_ascii_secret_is_refused(client: TestClient, queued: list[str]) -> None:
    response = client.post("/jobs/hourly-checks", headers={b"X-Cron-Secret": "é".encode()})

    assert response.status_code == 401


@pytest.mark.parametrize("given", ["", SECRET])
def test_endpoint_is_closed_when_no_secret_is_set(
    client: TestClient, queued: list[str], monkeypatch: pytest.MonkeyPatch, given: str
) -> None:
    monkeypatch.setattr(settings, "cron_secret", SecretStr(""))
    response = client.post("/jobs/hourly-checks", headers={"X-Cron-Secret": given})

    assert response.status_code == 401
    assert queued == []


def test_unknown_job_is_rejected(client: TestClient, queued: list[str]) -> None:
    assert client.post("/jobs/heartbeat", headers=HEADERS).status_code == 422
    assert queued == []


def test_queue_outage_is_reported(
    client: TestClient, queued: list[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail() -> None:
        raise OperationalError

    monkeypatch.setattr(jobs.check_all_accounts, "delay", fail)

    assert client.post("/jobs/hourly-checks", headers=HEADERS).status_code == 503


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

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from app import protection
from app.config import Settings, settings
from app.main import app

HEADER = "x-test-visitor"
VISITOR = {HEADER: "192.0.2.1"}


@pytest.fixture
def counter(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "client_ip_header", HEADER)
    monkeypatch.setattr(protection, "requests", protection.RequestCounter())
    monkeypatch.setattr(protection, "REQUESTS_PER_MINUTE", 3)


@pytest.mark.parametrize("path", ["/health", "/auth/me", "/missing"])
def test_every_answer_has_security_headers(client: TestClient, path: str) -> None:
    headers = client.get(path).headers

    assert headers["strict-transport-security"].startswith("max-age=")
    assert headers["x-content-type-options"] == "nosniff"
    assert headers["referrer-policy"] == "no-referrer"
    assert "frame-ancestors 'none'" in headers["content-security-policy"]


@pytest.mark.parametrize(
    "name",
    [
        "Content-Security-Policy",
        "Strict-Transport-Security",
        "X-Content-Type-Options",
        "Referrer-Policy",
    ],
)
def test_website_has_the_header_too(name: str) -> None:
    blueprint = (Path(__file__).parents[2] / "render.yaml").read_text()

    assert f"name: {name}\n" in blueprint


def test_api_docs_are_off_unless_asked_for() -> None:
    assert Settings.model_fields["api_docs"].default is False
    assert (app.openapi_url is not None) is settings.api_docs


@pytest.mark.parametrize(
    "origin", ["https://other.example", "null", f"{settings.frontend_url}.example"]
)
def test_changes_from_other_sites_are_refused(
    client: TestClient, logged_in: str, origin: str
) -> None:
    for path in ("/auth/logout", "/repos/import"):
        assert client.post(path, headers={"Origin": origin}).status_code == 403
    assert client.get("/auth/me").status_code == 200


@pytest.mark.parametrize("headers", [{}, {"Origin": settings.frontend_url}])
def test_own_site_and_programs_are_let_through(
    client: TestClient, logged_in: str, headers: dict[str, str]
) -> None:
    assert client.post("/auth/logout", headers=headers).status_code == 204


def test_too_many_requests_from_one_visitor(
    client: TestClient, counter: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(protection, "monotonic", lambda: 600.0)
    answers = [client.get("/health", headers=VISITOR) for _ in range(4)]
    other = client.get("/health", headers={HEADER: "192.0.2.2"})
    monkeypatch.setattr(protection, "monotonic", lambda: 660.0)
    later = client.get("/health", headers=VISITOR)

    assert [answer.status_code for answer in answers] == [200, 200, 200, 429]
    assert answers[-1].headers["retry-after"] == "60"
    assert other.status_code == later.status_code == 200


def test_the_site_can_read_a_refusal(
    client: TestClient, counter: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(protection, "REQUESTS_PER_MINUTE", 0)

    refused = client.get("/health", headers={**VISITOR, "Origin": settings.frontend_url})

    assert refused.status_code == 429
    assert refused.headers["access-control-allow-origin"] == settings.frontend_url


def test_the_site_can_read_a_crash(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    def crash(*args: object) -> None:
        raise RuntimeError("fake crash")

    monkeypatch.setattr("app.services.sessions.find_user", crash)
    client.cookies.set("access_token", "fake")

    crashed = client.get("/auth/me", headers={"Origin": settings.frontend_url})

    assert crashed.status_code == 500
    assert crashed.headers["access-control-allow-origin"] == settings.frontend_url
    assert "fake crash" not in crashed.text
    assert "fake crash" in caplog.text


def test_database_errors_do_not_show_values(db: Session, email: str) -> None:
    with pytest.raises(DBAPIError) as caught, db.begin_nested():
        db.execute(text("SELECT missing_column FROM users WHERE email = :email"), {"email": email})

    assert email not in str(caught.value)

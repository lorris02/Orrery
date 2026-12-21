from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.main import app
from app.models import LoginSession
from tests.helpers import PASSWORD, Outbox, last_code, log_in

COOKIE = "access_token"


def another_browser(email: str) -> TestClient:
    other = TestClient(app, base_url="https://testserver")
    assert log_in(other, email).status_code == 200
    return other


def test_copied_cookie_stops_working_after_logout(client: TestClient, logged_in: str) -> None:
    copied = client.cookies[COOKIE]
    client.post("/auth/logout")
    client.cookies.clear()
    client.cookies.set(COOKIE, copied)

    assert client.get("/auth/me").status_code == 401


def test_logout_keeps_other_browsers_logged_in(client: TestClient, logged_in: str) -> None:
    other = another_browser(logged_in)
    client.post("/auth/logout")

    assert other.get("/auth/me").status_code == 200


def test_logout_with_a_broken_cookie_is_fine(client: TestClient) -> None:
    client.cookies.set(COOKIE, "garbage")

    assert client.post("/auth/logout").status_code == 204


def test_email_change_ends_other_sessions(
    client: TestClient, logged_in: str, outbox: Outbox
) -> None:
    other = another_browser(logged_in)
    body = {"email": f"new-{logged_in}", "password": PASSWORD}
    assert client.post("/account/email", json=body).status_code == 202
    code = {"code": last_code(outbox)}
    assert client.post("/account/email/confirm", json=code).status_code == 200

    assert client.get("/auth/me").status_code == 200
    assert other.get("/auth/me").status_code == 401


def test_session_ends_after_its_time(client: TestClient, db: Session, logged_in: str) -> None:
    db.execute(update(LoginSession).values(expires_at=datetime.now(UTC) - timedelta(seconds=1)))
    db.commit()

    assert client.get("/auth/me").status_code == 401


def test_a_copy_of_the_database_opens_no_session(
    client: TestClient, db: Session, logged_in: str
) -> None:
    saved = db.scalars(select(LoginSession.id_hash)).one()
    client.cookies.clear()
    client.cookies.set(COOKIE, saved)

    assert client.get("/auth/me").status_code == 401

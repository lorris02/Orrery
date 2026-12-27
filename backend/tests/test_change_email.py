from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from httpx2 import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import AuthToken
from app.services import emails
from tests.helpers import PASSWORD, Delivered, Outbox, last_code, log_in, sign_up, verify


@pytest.fixture
def new_email() -> str:
    return f"{uuid4().hex}@example.com"


def ask(client: TestClient, email: str, password: str = PASSWORD) -> Response:
    return client.post("/account/email", json={"email": email, "password": password})


def confirm(client: TestClient, code: str) -> Response:
    return client.post("/account/email/confirm", json={"code": code})


def wrong(code: str) -> str:
    return f"{(int(code) + 1) % 1_000_000:06d}"


def test_email_changes_only_after_the_code(
    client: TestClient, outbox: Outbox, logged_in: str, new_email: str
) -> None:
    assert ask(client, new_email.upper()).status_code == 202
    assert outbox[-1][0] == new_email
    assert client.get("/auth/me").json()["email"] == logged_in

    response = confirm(client, last_code(outbox))

    assert response.status_code == 200
    assert response.json()["email"] == new_email
    assert client.get("/auth/me").json()["email"] == new_email
    assert log_in(client, logged_in).status_code == 401
    assert log_in(client, new_email).status_code == 200


def test_code_is_delivered_to_the_new_address(
    client: TestClient, delivered: Delivered, logged_in: str, new_email: str
) -> None:
    emails.send_waiting()
    delivered.clear()
    ask(client, new_email)
    emails.send_waiting()

    assert [message[0] for message in delivered] == [new_email]


def test_old_address_is_told(
    client: TestClient, outbox: Outbox, logged_in: str, new_email: str
) -> None:
    ask(client, new_email)
    confirm(client, last_code(outbox))

    to, _, body = outbox[-1]
    assert to == logged_in
    assert new_email not in body
    assert f"{settings.frontend_url}/contact" in body


def test_wrong_password_sends_nothing(
    client: TestClient, outbox: Outbox, logged_in: str, new_email: str
) -> None:
    outbox.clear()

    assert ask(client, new_email, "wrong-fake-password").status_code == 403
    assert outbox == []


def test_taken_email_is_refused(
    client: TestClient, outbox: Outbox, logged_in: str, new_email: str
) -> None:
    sign_up(client, outbox, new_email)

    assert ask(client, new_email).status_code == 409
    assert ask(client, logged_in).status_code == 409


def test_email_taken_while_waiting_is_refused(
    client: TestClient, outbox: Outbox, logged_in: str, new_email: str
) -> None:
    ask(client, new_email)
    code = last_code(outbox)
    sign_up(client, outbox, new_email)

    assert confirm(client, code).status_code == 409
    assert client.get("/auth/me").json()["email"] == logged_in


def test_code_works_once_and_expires(
    client: TestClient, db: Session, outbox: Outbox, logged_in: str, new_email: str
) -> None:
    ask(client, new_email)
    code = last_code(outbox)
    assert confirm(client, code).status_code == 200
    assert confirm(client, code).status_code == 400

    ask(client, logged_in)
    code = last_code(outbox)
    token = db.scalars(
        select(AuthToken).where(AuthToken.type == "email", AuthToken.used_at.is_(None))
    ).one()
    token.expires_at = datetime.now(UTC) - timedelta(seconds=1)
    db.commit()
    assert confirm(client, code).status_code == 400


def test_sixth_code_attempt_is_blocked(
    client: TestClient, outbox: Outbox, logged_in: str, new_email: str
) -> None:
    ask(client, new_email)
    code = last_code(outbox)
    for _ in range(5):
        assert confirm(client, wrong(code)).status_code == 400

    assert confirm(client, code).status_code == 429


def test_sixth_request_is_blocked(client: TestClient, logged_in: str, new_email: str) -> None:
    for _ in range(5):
        assert ask(client, new_email).status_code == 202

    assert ask(client, new_email).status_code == 429


def test_another_user_can_not_use_the_code(
    client: TestClient, outbox: Outbox, logged_in: str, new_email: str
) -> None:
    ask(client, new_email)
    code = last_code(outbox)
    other = f"{uuid4().hex}@example.com"
    verify(client, other, sign_up(client, outbox, other))
    log_in(client, other)

    assert confirm(client, code).status_code == 400


def test_change_cancels_codes_sent_to_the_old_address(
    client: TestClient, outbox: Outbox, logged_in: str, new_email: str
) -> None:
    client.post("/auth/password-reset", json={"email": logged_in})
    old_code = last_code(outbox)
    ask(client, new_email)
    confirm(client, last_code(outbox))

    body = {"email": new_email, "code": old_code, "password": "another-fake-password"}
    assert client.post("/auth/password-reset/confirm", json=body).status_code == 400


def test_used_up_email_limit_returns_503(
    client: TestClient, logged_in: str, new_email: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "email_daily_limit", 0)

    assert ask(client, new_email).status_code == 503


def test_login_is_required(client: TestClient, new_email: str) -> None:
    assert ask(client, new_email).status_code == 401
    assert confirm(client, "123456").status_code == 401

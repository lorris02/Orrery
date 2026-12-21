from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from httpx2 import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AuthToken
from tests.helpers import Outbox, last_code, sign_up, verify


def resend(client: TestClient, email: str) -> Response:
    return client.post("/auth/resend-code", json={"email": email})


def test_resent_code_verifies_after_first_expired(
    client: TestClient, db: Session, outbox: Outbox, email: str
) -> None:
    sign_up(client, outbox, email)
    token = db.scalars(select(AuthToken)).one()
    token.expires_at = datetime.now(UTC) - timedelta(seconds=1)
    db.commit()

    assert resend(client, email).status_code == 202
    assert len(outbox) == 2
    assert verify(client, email, last_code(outbox)).status_code == 200


def test_resending_cancels_the_old_code(client: TestClient, outbox: Outbox, email: str) -> None:
    old = sign_up(client, outbox, email)
    resend(client, email)
    if old == last_code(outbox):
        pytest.skip("the same random code was drawn twice")

    assert verify(client, email, old).status_code == 400


def test_unknown_and_verified_emails_get_same_answer_but_no_email(
    client: TestClient, outbox: Outbox, email: str
) -> None:
    code = sign_up(client, outbox, email)
    pending = resend(client, email)
    verify(client, email, last_code(outbox))
    outbox.clear()

    verified = resend(client, email)
    unknown = resend(client, f"{uuid4().hex}@example.com")

    assert code
    assert pending.status_code == verified.status_code == unknown.status_code == 202
    assert pending.content == verified.content == unknown.content
    assert outbox == []


def test_sixth_resend_is_blocked(client: TestClient, outbox: Outbox, email: str) -> None:
    sign_up(client, outbox, email)
    for _ in range(5):
        assert resend(client, email).status_code == 202

    assert resend(client, email).status_code == 429
    assert len(outbox) == 6


def test_failed_resend_keeps_the_old_code(
    client: TestClient, outbox: Outbox, email: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail(to: str, subject: str, body: str) -> None:
        raise ConnectionRefusedError

    code = sign_up(client, outbox, email)
    monkeypatch.setattr("app.services.auth.send_email", fail)

    assert resend(client, email).status_code == 503
    assert verify(client, email, code).status_code == 200

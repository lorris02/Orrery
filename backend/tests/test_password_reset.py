from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from httpx2 import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AuthToken
from tests.helpers import PASSWORD, Outbox, last_code, log_in, sign_up, verify

NEW_PASSWORD = "new-fake-password"


@pytest.fixture
def account(client: TestClient, outbox: Outbox, email: str) -> str:
    assert verify(client, email, sign_up(client, outbox, email)).status_code == 200
    outbox.clear()
    return email


def request_reset(client: TestClient, email: str) -> Response:
    return client.post("/auth/password-reset", json={"email": email})


def confirm(client: TestClient, email: str, code: str, password: str = NEW_PASSWORD) -> Response:
    return client.post(
        "/auth/password-reset/confirm", json={"email": email, "code": code, "password": password}
    )


def wrong(code: str) -> str:
    return f"{(int(code) + 1) % 1_000_000:06d}"


def test_reset_sets_password_that_works_for_login(
    client: TestClient, outbox: Outbox, account: str
) -> None:
    assert request_reset(client, account.upper()).status_code == 202
    assert [message[0] for message in outbox] == [account]
    assert confirm(client, account, last_code(outbox)).status_code == 204

    assert log_in(client, account, PASSWORD).status_code == 401
    assert log_in(client, account, NEW_PASSWORD).status_code == 200


def test_unknown_email_gets_same_answer_but_no_email(
    client: TestClient, outbox: Outbox, account: str
) -> None:
    known = request_reset(client, account)
    outbox.clear()
    unknown = request_reset(client, f"{uuid4().hex}@example.com")

    assert known.status_code == unknown.status_code == 202
    assert known.content == unknown.content
    assert outbox == []


def test_code_works_only_once(client: TestClient, outbox: Outbox, account: str) -> None:
    request_reset(client, account)
    code = last_code(outbox)

    assert confirm(client, account, code).status_code == 204
    assert confirm(client, account, code, "another-fake-password").status_code == 400
    assert log_in(client, account, NEW_PASSWORD).status_code == 200


def test_expired_code_is_rejected(
    client: TestClient, db: Session, outbox: Outbox, account: str
) -> None:
    request_reset(client, account)
    token = db.scalars(select(AuthToken).where(AuthToken.type == "reset")).one()
    token.expires_at = datetime.now(UTC) - timedelta(seconds=1)
    db.commit()

    assert confirm(client, account, last_code(outbox)).status_code == 400
    assert log_in(client, account).status_code == 200


def test_new_request_cancels_the_old_code(client: TestClient, outbox: Outbox, account: str) -> None:
    request_reset(client, account)
    old = last_code(outbox)
    request_reset(client, account)
    if old == last_code(outbox):
        pytest.skip("the same random code was drawn twice")

    assert confirm(client, account, old).status_code == 400


def test_codes_only_work_for_their_own_purpose(
    client: TestClient, outbox: Outbox, email: str
) -> None:
    verify_code = sign_up(client, outbox, email)
    request_reset(client, email)
    reset_code = last_code(outbox)
    if verify_code == reset_code:
        pytest.skip("the same random code was drawn twice")

    assert confirm(client, email, verify_code).status_code == 400
    assert verify(client, email, reset_code).status_code == 400


def test_sixth_code_attempt_is_blocked(client: TestClient, outbox: Outbox, account: str) -> None:
    request_reset(client, account)
    code = last_code(outbox)
    for _ in range(5):
        assert confirm(client, account, wrong(code)).status_code == 400

    assert confirm(client, account, code).status_code == 429
    assert log_in(client, account).status_code == 200


def test_sixth_request_is_blocked(client: TestClient, outbox: Outbox, account: str) -> None:
    for _ in range(5):
        assert request_reset(client, account).status_code == 202

    assert request_reset(client, account).status_code == 429
    assert len(outbox) == 5


def test_reset_lifts_login_lockout(client: TestClient, outbox: Outbox, account: str) -> None:
    for _ in range(6):
        blocked = log_in(client, account, "wrong-test-password")
    assert blocked.status_code == 429
    request_reset(client, account)
    confirm(client, account, last_code(outbox))

    assert log_in(client, account, NEW_PASSWORD).status_code == 200


def test_reset_logs_out_existing_sessions(client: TestClient, outbox: Outbox, account: str) -> None:
    log_in(client, account)
    assert client.get("/auth/me").status_code == 200
    request_reset(client, account)
    confirm(client, account, last_code(outbox))

    assert client.get("/auth/me").status_code == 401


def test_reset_also_confirms_the_email(client: TestClient, outbox: Outbox, email: str) -> None:
    sign_up(client, outbox, email)
    request_reset(client, email)
    confirm(client, email, last_code(outbox))

    assert log_in(client, email, NEW_PASSWORD).status_code == 200


def test_short_password_is_rejected_and_keeps_the_code(
    client: TestClient, outbox: Outbox, account: str
) -> None:
    request_reset(client, account)
    code = last_code(outbox)

    assert confirm(client, account, code, "q7Zp").status_code == 422
    assert confirm(client, account, code).status_code == 204


def test_failed_email_returns_503(
    client: TestClient, account: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail(to: str, subject: str, body: str) -> None:
        raise ConnectionRefusedError

    monkeypatch.setattr("app.services.auth.send_email", fail)

    assert request_reset(client, account).status_code == 503

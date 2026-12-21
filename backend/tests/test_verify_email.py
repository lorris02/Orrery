import re
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from httpx2 import Response
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.models import AuthToken, User

Outbox = list[tuple[str, str, str]]
PASSWORD = "fake-test-password"


@pytest.fixture
def email() -> str:
    # Attempt counters live in the dev Redis, so each test uses its own address.
    return f"{uuid4().hex}@example.com"


def sign_up(client: TestClient, outbox: Outbox, email: str) -> str:
    response = client.post("/auth/signup", json={"email": email, "password": PASSWORD})
    assert response.status_code == 201
    match = re.search(r"\b\d{6}\b", outbox[-1][2])
    assert match is not None
    return match.group()


def verify(client: TestClient, email: str, code: str) -> Response:
    return client.post("/auth/verify-email", json={"email": email, "code": code})


def wrong(code: str) -> str:
    return f"{(int(code) + 1) % 1_000_000:06d}"


def is_verified(db: Session, email: str) -> bool:
    return db.scalars(select(User.email_verified).where(User.email == email)).one()


def test_signup_emails_code_and_stores_only_its_hash(
    client: TestClient, db: Session, outbox: Outbox, email: str
) -> None:
    code = sign_up(client, outbox, email)

    assert [message[0] for message in outbox] == [email]
    token = db.scalars(select(AuthToken)).one()
    assert token.type == "verify"
    assert re.fullmatch(r"[0-9a-f]{64}", token.token_hash)
    assert code != token.token_hash
    assert is_verified(db, email) is False


def test_right_code_verifies_email(
    client: TestClient, db: Session, outbox: Outbox, email: str
) -> None:
    code = sign_up(client, outbox, email)

    response = verify(client, email.upper(), code)

    assert response.status_code == 200
    assert response.json()["email_verified"] is True
    assert is_verified(db, email) is True


def test_wrong_code_is_rejected(
    client: TestClient, db: Session, outbox: Outbox, email: str
) -> None:
    code = sign_up(client, outbox, email)

    assert verify(client, email, wrong(code)).status_code == 400
    assert is_verified(db, email) is False


def test_code_works_only_once(client: TestClient, outbox: Outbox, email: str) -> None:
    code = sign_up(client, outbox, email)

    assert verify(client, email, code).status_code == 200
    assert verify(client, email, code).status_code == 400


def test_expired_code_is_rejected(
    client: TestClient, db: Session, outbox: Outbox, email: str
) -> None:
    code = sign_up(client, outbox, email)
    token = db.scalars(select(AuthToken)).one()
    token.expires_at = datetime.now(UTC) - timedelta(seconds=1)
    db.commit()

    assert verify(client, email, code).status_code == 400
    assert is_verified(db, email) is False


def test_code_from_another_account_is_rejected(
    client: TestClient, db: Session, outbox: Outbox, email: str
) -> None:
    code = sign_up(client, outbox, email)
    other = f"{uuid4().hex}@example.com"
    other_code = sign_up(client, outbox, other)
    if code == other_code:
        pytest.skip("both accounts drew the same random code")

    assert verify(client, other, code).status_code == 400
    assert is_verified(db, other) is False


def test_unknown_email_gets_same_answer_as_wrong_code(
    client: TestClient, outbox: Outbox, email: str
) -> None:
    code = sign_up(client, outbox, email)
    wrong_code = verify(client, email, wrong(code))
    unknown = verify(client, f"{uuid4().hex}@example.com", code)

    assert unknown.status_code == wrong_code.status_code == 400
    assert unknown.json() == wrong_code.json()


def test_sixth_attempt_is_blocked_even_with_right_code(
    client: TestClient, db: Session, outbox: Outbox, email: str
) -> None:
    code = sign_up(client, outbox, email)
    for _ in range(5):
        assert verify(client, email, wrong(code)).status_code == 400

    assert verify(client, email, code).status_code == 429
    assert is_verified(db, email) is False


@pytest.mark.parametrize("code", ["12345", "1234567", "abcdef"])
def test_malformed_code_is_invalid_input(client: TestClient, email: str, code: str) -> None:
    assert verify(client, email, code).status_code == 422


def test_failed_email_leaves_no_account(
    client: TestClient, db: Session, monkeypatch: pytest.MonkeyPatch, email: str
) -> None:
    def fail(to: str, subject: str, body: str) -> None:
        raise ConnectionRefusedError

    monkeypatch.setattr("app.services.auth.send_email", fail)
    response = client.post("/auth/signup", json={"email": email, "password": PASSWORD})

    assert response.status_code == 503
    assert db.scalar(select(func.count()).select_from(User)) == 0


def test_deleting_user_deletes_tokens(
    client: TestClient, db: Session, outbox: Outbox, email: str
) -> None:
    sign_up(client, outbox, email)
    db.execute(delete(User).where(User.email == email))

    assert db.scalar(select(func.count()).select_from(AuthToken)) == 0

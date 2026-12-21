from datetime import UTC, datetime, timedelta
from uuid import uuid4

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.config import settings
from app.models import User
from app.ratelimit import WINDOW_SECONDS
from app.redis_client import redis_client
from tests.helpers import PASSWORD, Outbox, log_in, sign_up, verify

WRONG = "wrong-test-password"


@pytest.fixture
def account(client: TestClient, outbox: Outbox, email: str) -> str:
    assert verify(client, email, sign_up(client, outbox, email)).status_code == 200
    return email


def test_login_sets_http_only_cookie_that_identifies_user(client: TestClient, account: str) -> None:
    response = log_in(client, account.upper())

    assert response.status_code == 200
    assert response.json()["email"] == account
    cookie = response.headers["set-cookie"].lower()
    assert cookie.startswith("access_token=")
    assert "httponly" in cookie
    assert "samesite=lax" in cookie
    me = client.get("/auth/me")
    assert me.status_code == 200
    assert me.json()["email"] == account


@pytest.mark.parametrize("secure", [True, False])
def test_cookie_secure_follows_setting(
    client: TestClient, account: str, monkeypatch: pytest.MonkeyPatch, secure: bool
) -> None:
    monkeypatch.setattr(settings, "cookie_secure", secure)

    cookie = log_in(client, account).headers["set-cookie"].lower()

    assert ("; secure" in cookie) is secure


def test_logout_clears_cookie(client: TestClient, account: str) -> None:
    log_in(client, account)

    assert client.post("/auth/logout").status_code == 204
    assert client.get("/auth/me").status_code == 401


def test_wrong_password_and_unknown_email_get_same_answer(client: TestClient, account: str) -> None:
    wrong = log_in(client, account, WRONG)
    unknown = log_in(client, f"{uuid4().hex}@example.com")

    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()
    assert "set-cookie" not in wrong.headers


def test_unverified_account_cannot_log_in(client: TestClient, outbox: Outbox, email: str) -> None:
    sign_up(client, outbox, email)

    right = log_in(client, email)
    wrong = log_in(client, email, WRONG)

    assert right.status_code == 403
    assert "set-cookie" not in right.headers
    assert wrong.status_code == 401


def test_account_without_password_cannot_log_in(
    client: TestClient, db: Session, email: str
) -> None:
    db.add(User(email=email, google_id=uuid4().hex, email_verified=True))
    db.commit()

    assert log_in(client, email).status_code == 401


def test_sixth_wrong_password_is_blocked_for_fifteen_minutes(
    client: TestClient, account: str
) -> None:
    key = f"login_fail:{account}"
    for _ in range(4):
        assert log_in(client, account, WRONG).status_code == 401
    redis_client.expire(key, 60)
    assert log_in(client, account, WRONG).status_code == 401

    assert log_in(client, account, WRONG).status_code == 429
    assert log_in(client, account, PASSWORD).status_code == 429
    assert WINDOW_SECONDS - 30 < redis_client.ttl(key) <= WINDOW_SECONDS


def test_successful_login_resets_failures(client: TestClient, account: str) -> None:
    for _ in range(4):
        log_in(client, account, WRONG)
    assert log_in(client, account).status_code == 200

    for _ in range(4):
        assert log_in(client, account, WRONG).status_code == 401
    assert log_in(client, account).status_code == 200


def test_me_without_cookie_is_unauthorized(client: TestClient) -> None:
    assert client.get("/auth/me").status_code == 401


@pytest.mark.parametrize("problem", ["none", "forged", "expired", "garbage"])
def test_me_accepts_only_intact_tokens(client: TestClient, account: str, problem: str) -> None:
    log_in(client, account)
    secret = settings.jwt_secret.get_secret_value()
    payload = jwt.decode(client.cookies["access_token"], secret, algorithms=["HS256"])
    if problem == "expired":
        payload["exp"] = datetime.now(UTC) - timedelta(hours=1)
    token = jwt.encode(payload, "f" * 64 if problem == "forged" else secret, algorithm="HS256")
    client.cookies.clear()
    client.cookies.set("access_token", "garbage" if problem == "garbage" else token)

    assert client.get("/auth/me").status_code == (200 if problem == "none" else 401)


def test_me_rejects_deleted_user(client: TestClient, db: Session, account: str) -> None:
    log_in(client, account)
    db.execute(delete(User).where(User.email == account))
    db.commit()

    assert client.get("/auth/me").status_code == 401

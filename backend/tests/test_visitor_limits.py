import threading
import time
from collections.abc import Iterator
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pwdlib import PasswordHash
from pwdlib.hashers.argon2 import Argon2Hasher
from sqlalchemy.orm import Session

from app import security
from app.config import settings
from app.models import User
from app.redis_client import redis_client
from tests.helpers import PASSWORD, Outbox, log_in, sign_up, verify

HEADER = "x-test-visitor"


@pytest.fixture(autouse=True)
def visitor_header(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "client_ip_header", HEADER)


@pytest.fixture
def visitor() -> Iterator[str]:
    # A random documentation-only address, because the counters live in the dev Redis.
    part = uuid4().hex
    address = f"2001:db8:{part[:4]}:{part[4:8]}::1"
    yield address
    for key in redis_client.scan_iter(f"visitor:*:2001:db8:{part[:4].lstrip('0') or '0'}:*"):
        redis_client.delete(key)


def sign_up_from(client: TestClient, address: str) -> int:
    body = {"email": f"{uuid4().hex}@example.com", "password": PASSWORD}
    return client.post("/auth/signup", json=body, headers={HEADER: address}).status_code


def test_sixth_signup_from_one_address_is_refused(client: TestClient, visitor: str) -> None:
    assert [sign_up_from(client, visitor) for _ in range(6)] == [201] * 5 + [429]


def test_one_home_network_counts_as_one_visitor(client: TestClient, visitor: str) -> None:
    for _ in range(5):
        sign_up_from(client, visitor)

    assert sign_up_from(client, visitor.removesuffix("1") + "abcd") == 429


def test_other_visitors_are_not_affected(client: TestClient, visitor: str) -> None:
    for _ in range(6):
        sign_up_from(client, visitor)

    assert sign_up_from(client, f"2001:db9:{uuid4().hex[:4]}::1") == 201


@pytest.mark.parametrize(
    ("path", "limit"),
    [("/auth/login", 30), ("/auth/password-reset", 5), ("/auth/resend-code", 10)],
)
def test_each_form_has_its_own_limit(
    client: TestClient, visitor: str, path: str, limit: int
) -> None:
    codes = [
        client.post(
            path,
            json={"email": f"{uuid4().hex}@example.com", "password": PASSWORD},
            headers={HEADER: visitor},
        ).status_code
        for _ in range(limit + 1)
    ]

    assert 429 not in codes[:-1]
    assert codes[-1] == 429


@pytest.mark.parametrize("address", [None, "not-an-address"])
def test_unknown_address_is_let_through(client: TestClient, address: str | None) -> None:
    headers = {HEADER: address} if address else {}
    for _ in range(7):
        body = {"email": f"{uuid4().hex}@example.com", "password": PASSWORD}
        assert client.post("/auth/signup", json=body, headers=headers).status_code == 201


def test_busy_server_gives_a_clear_answer_and_no_failed_attempt(
    client: TestClient, outbox: Outbox, email: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    verify(client, email, sign_up(client, outbox, email))
    monkeypatch.setattr(security, "HASH_WAIT_SECONDS", 0)
    slots = security._hash_slots
    assert slots.acquire() and slots.acquire()
    try:
        for _ in range(6):
            response = log_in(client, email)
            assert response.status_code == 503
            assert response.headers["retry-after"]
    finally:
        slots.release()
        slots.release()

    assert log_in(client, email).status_code == 200


def test_only_two_passwords_are_checked_at_once(monkeypatch: pytest.MonkeyPatch) -> None:
    running, peak, lock = 0, 0, threading.Lock()

    class SlowHasher:
        def hash(self, password: str) -> str:
            nonlocal running, peak
            with lock:
                running += 1
                peak = max(peak, running)
            time.sleep(0.02)
            with lock:
                running -= 1
            return "hash"

    monkeypatch.setattr(security, "_password_hash", SlowHasher())
    threads = [threading.Thread(target=security.hash_password, args=("x",)) for _ in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert peak == 2


def test_password_hashes_use_19_mb() -> None:
    assert "$m=19456,t=2,p=1$" in security.PASSWORD_HASHER.hash(PASSWORD)


def test_old_password_hash_is_updated_at_login(
    client: TestClient, db: Session, email: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    old = PasswordHash([Argon2Hasher(time_cost=1, memory_cost=16, parallelism=1)]).hash(PASSWORD)
    user = User(email=email, password_hash=old, email_verified=True)
    db.add(user)
    db.commit()

    assert log_in(client, email).status_code == 200
    assert user.password_hash != old
    assert client.get("/auth/me").status_code == 200
    assert log_in(client, email).status_code == 200

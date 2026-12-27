from collections.abc import Callable
from datetime import UTC, datetime
from uuid import uuid4

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import GithubAccount, LoginSession, ScheduledWork, User
from app.security import hash_password, verify_password
from app.services import auth, work
from tests.fake_github import FakeGithub, connect
from tests.helpers import PASSWORD, Delivered, Outbox, last_code, log_in

HEADER = "x-test-visitor"
NEW_PASSWORD = "another-fake-password"
Visit = Callable[[int], None]


@pytest.fixture
def visit(client: TestClient, logged_in: str, monkeypatch: pytest.MonkeyPatch) -> Visit:
    monkeypatch.setattr(settings, "client_ip_header", HEADER)
    # Random documentation-only networks, because the counters live in the dev Redis.
    part = uuid4().hex
    return lambda number: client.headers.update(
        {HEADER: f"2001:db8:{part[:4]}:{int(part[4:7], 16) + number:x}::1"}
    )


def ask_for_reset(client: TestClient, outbox: Outbox, email: str) -> str:
    assert client.post("/auth/password-reset", json={"email": email}).status_code == 202
    return last_code(outbox)


def reset(client: TestClient, email: str, code: str) -> int:
    body = {"email": email, "code": code, "password": NEW_PASSWORD}
    return client.post("/auth/password-reset/confirm", json=body).status_code


def test_someone_else_cannot_lock_a_user_out(
    client: TestClient, outbox: Outbox, logged_in: str, visit: Visit
) -> None:
    code = ask_for_reset(client, outbox, logged_in)
    wrong = "000000" if code != "000000" else "111111"
    visit(1)
    logins = [log_in(client, logged_in, "wrong-password-1").status_code for _ in range(6)]
    resets = [reset(client, logged_in, wrong) for _ in range(6)]
    assert logins == [401] * 5 + [429]
    assert resets == [400] * 5 + [429]

    visit(2)
    assert log_in(client, logged_in).status_code == 200
    assert reset(client, logged_in, code) == 204


def test_guessing_from_many_addresses_is_still_limited(
    client: TestClient, logged_in: str, visit: Visit, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(auth, "LOGINS_PER_ACCOUNT", 7)
    answers = []
    for number in range(8):
        visit(number)
        answers.append(log_in(client, logged_in, "wrong-password-1").status_code)

    assert answers == [401] * 7 + [429]


def test_login_with_a_password_that_was_just_changed(
    client: TestClient, db: Session, logged_in: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    def change_meanwhile(password: str, password_hash: str | None) -> tuple[bool, str | None]:
        result = verify_password(password, password_hash)
        user = db.scalars(select(User).where(User.email == logged_in)).one()
        user.password_hash = hash_password(NEW_PASSWORD)
        db.commit()
        return result

    monkeypatch.setattr(auth, "verify_password", change_meanwhile)
    sessions = len(db.scalars(select(LoginSession)).all())

    assert log_in(client, logged_in).status_code == 401
    assert len(db.scalars(select(LoginSession)).all()) == sessions


def test_password_change_does_not_undo_a_reset(
    client: TestClient, db: Session, logged_in: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    def reset_meanwhile(password: str) -> None:
        user = db.scalars(select(User).where(User.email == logged_in)).one()
        user.password_hash = hash_password("the-reset-password")
        db.commit()

    monkeypatch.setattr(auth, "refuse_leaked", reset_meanwhile)
    body = {"current_password": PASSWORD, "new_password": NEW_PASSWORD}

    assert client.post("/account/password", json=body).status_code == 403
    saved = db.scalars(select(User.password_hash).where(User.email == logged_in)).one()
    assert verify_password("the-reset-password", saved)[0]


def test_old_address_is_warned_at_once(
    client: TestClient,
    outbox: Outbox,
    delivered: Delivered,
    logged_in: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    new = f"new-{logged_in}"
    client.post("/account/email", json={"email": new, "password": PASSWORD})
    # The places that are left today are kept for codes and warnings.
    monkeypatch.setattr(settings, "email_code_reserve", settings.email_daily_limit)
    client.post("/account/email/confirm", json={"code": last_code(outbox)})

    assert [args[1] for args in delivered if args[0] == logged_in][-1] == "Your email was changed"


@pytest.fixture
def lost_key(client: TestClient, db: Session, github: FakeGithub, logged_in: str) -> GithubAccount:
    connect(client)
    account = db.scalars(select(GithubAccount)).one()
    account.access_token = Fernet(Fernet.generate_key()).encrypt(b"fake-access-1").decode()
    db.commit()
    return account


def test_unreadable_token_asks_to_reconnect(
    client: TestClient, db: Session, lost_key: GithubAccount
) -> None:
    for _ in range(work.LOST_AFTER_TRIES):
        row = db.get_one(ScheduledWork, (lost_key.id, "check"), populate_existing=True)
        row.due_at = datetime.now(UTC)
        db.commit()
        work.run_due()
    assert client.get("/github").json()["needs_reconnect"] is True

    connect(client)
    assert client.get("/github").json()["needs_reconnect"] is False


def test_unreadable_token_does_not_stop_leaving(
    client: TestClient, lost_key: GithubAccount
) -> None:
    assert client.delete("/github").status_code == 204
    assert client.request("DELETE", "/account", json={"password": PASSWORD}).status_code == 204

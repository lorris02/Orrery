import smtplib
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Email, NotificationSettings, User
from app.redis_client import redis_client
from app.services import emails
from app.services.alerts import get_settings
from tests.helpers import PASSWORD, Delivered, log_in, sign_up, verify

pytestmark = pytest.mark.usefixtures("job_session")
NOW = datetime.now(UTC)


@pytest.fixture
def user(db: Session, email: str) -> User:
    user = User(email=email, password_hash="fake-hash")
    db.add(user)
    db.commit()
    return user


def fail_with(monkeypatch: pytest.MonkeyPatch, error: Exception) -> Callable[[], int]:
    calls = 0

    def send(*args: str) -> None:
        nonlocal calls
        calls += 1
        raise error

    monkeypatch.setattr(emails, "send_email", send)
    return lambda: calls


def add(db: Session, user: User, kind: str = "alert", body: str = "Hello") -> Email:
    emails.add(db, user.id, kind, f"A {kind}", body)
    db.commit()
    return db.scalars(select(Email).order_by(Email.id.desc()).limit(1)).one()


def make_due(db: Session, email: Email) -> None:
    email.next_try_at = datetime.now(UTC) - timedelta(seconds=1)
    db.commit()


def pretend_sent(db: Session, user: User, amount: int, when: datetime = NOW) -> None:
    db.add_all(
        Email(
            user_id=user.id,
            kind="alert",
            subject="x",
            state="sent",
            next_try_at=when,
            created_at=when,
            sent_at=when,
        )
        for _ in range(amount)
    )
    db.commit()


def test_waiting_email_is_sent_and_its_text_removed(
    db: Session, user: User, delivered: Delivered
) -> None:
    email = add(db, user, body="Secret text")
    assert email.body is not None and "Secret text" not in email.body

    assert emails.send_waiting() is None

    [(to, subject, body, key)] = delivered
    assert (to, subject, body) == (user.email, "A alert", "Secret text")
    assert key.startswith(f"{email.id}-")
    assert email.state == "sent"
    assert db.scalars(select(Email.body)).all() == [None]
    emails.send_waiting()
    assert len(delivered) == 1


def test_email_survives_an_outage(
    db: Session, user: User, delivered: Delivered, monkeypatch: pytest.MonkeyPatch
) -> None:
    email = add(db, user)
    fail_with(monkeypatch, ConnectionRefusedError())
    waits = []
    for _ in range(4):
        make_due(db, email)
        wait = emails.send_waiting()
        assert wait is not None
        waits.append(round(wait / 60))
    assert waits == [1, 5, 30, 60]
    assert email.state == "waiting"

    monkeypatch.setattr(emails, "send_email", lambda *args: delivered.append(args))
    make_due(db, email)
    emails.send_waiting()
    assert (len(delivered), email.state) == (1, "sent")


def test_email_is_given_up_after_a_day(
    db: Session, user: User, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls = fail_with(monkeypatch, ConnectionRefusedError())
    email = add(db, user)
    for _ in range(emails.MAX_ATTEMPTS + 3):
        make_due(db, email)
        emails.send_waiting()

    assert calls() == emails.MAX_ATTEMPTS == 27
    assert (email.state, email.body) == ("failed", None)


def test_every_try_uses_the_same_key(
    db: Session, user: User, monkeypatch: pytest.MonkeyPatch
) -> None:
    keys = []

    def send(*args: str) -> None:
        keys.append(args[3])
        raise TimeoutError

    monkeypatch.setattr(emails, "send_email", send)
    email = add(db, user)
    for _ in range(2):
        make_due(db, email)
        emails.send_waiting()

    assert len(keys) == 2 and len(set(keys)) == 1


def test_twenty_a_day_are_kept_for_codes(
    db: Session, user: User, delivered: Delivered, monkeypatch: pytest.MonkeyPatch
) -> None:
    pretend_sent(db, user, 79)
    first, second = add(db, user), add(db, user)
    code = add(db, user, "code")
    emails.send_waiting()

    assert [subject for _, subject, *_ in delivered] == ["A code"]
    assert (first.state, second.state, code.state) == ("waiting", "waiting", "sent")
    assert first.next_try_at.astimezone(UTC).date() == datetime.now(UTC).date() + timedelta(days=1)


def test_codes_are_sent_first(db: Session, user: User, delivered: Delivered) -> None:
    add(db, user)
    add(db, user, "code")
    emails.send_waiting()

    assert [subject for _, subject, *_ in delivered] == ["A code", "A alert"]


def test_yesterdays_emails_do_not_count(db: Session, user: User, delivered: Delivered) -> None:
    pretend_sent(db, user, 100, datetime.now(UTC) - timedelta(days=1))
    add(db, user)
    emails.send_waiting()

    assert len(delivered) == 1


def test_hosts_own_limit_waits_for_tomorrow(
    db: Session, user: User, monkeypatch: pytest.MonkeyPatch
) -> None:
    fail_with(monkeypatch, smtplib.SMTPDataError(451, b"Daily quota exceeded"))
    email = add(db, user)
    emails.send_waiting()

    assert email.state == "waiting"
    assert email.next_try_at.astimezone(UTC).date() > datetime.now(UTC).date()


def test_used_up_quota_stops_new_codes(
    client: TestClient, db: Session, user: User, monkeypatch: pytest.MonkeyPatch
) -> None:
    fail_with(monkeypatch, smtplib.SMTPDataError(451, b"Daily quota exceeded"))
    add(db, user, "code")
    emails.send_waiting()

    assert client.post("/auth/resend-code", json={"email": user.email}).status_code == 503
    assert 0 < redis_client.ttl(emails.QUOTA_KEY) <= 24 * 60 * 60


def test_code_is_tried_until_it_expires(
    db: Session, user: User, monkeypatch: pytest.MonkeyPatch
) -> None:
    fail_with(monkeypatch, ConnectionRefusedError())
    code = add(db, user, "code")
    waits = []
    for _ in range(6):
        make_due(db, code)
        wait = emails.send_waiting("code")
        assert wait is not None
        waits.append(round(wait / 60))

    assert waits == [1, 5, 5, 5, 5, 5]


def test_new_code_replaces_the_waiting_one(
    client: TestClient,
    db: Session,
    outbox: list[tuple[str, str, str]],
    email: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fail_with(monkeypatch, ConnectionRefusedError())
    sign_up(client, outbox, email)
    client.post("/auth/resend-code", json={"email": email})

    assert db.scalars(select(Email.state).where(Email.kind == "code")).all() == ["waiting"]


def test_refused_address_pauses_alerts(
    db: Session, user: User, monkeypatch: pytest.MonkeyPatch
) -> None:
    get_settings(db, user.id)
    fail_with(monkeypatch, smtplib.SMTPRecipientsRefused({user.email: (550, b"No such user")}))
    email = add(db, user)
    emails.send_waiting()

    assert email.state == "failed"
    saved = db.scalars(select(NotificationSettings)).one()
    assert (saved.email_enabled, saved.refused_address) == (True, user.email)


def test_refused_address_is_shown_until_it_changes(
    client: TestClient, db: Session, logged_in: str
) -> None:
    def refused() -> bool:
        return bool(client.get("/settings/notifications").json()["email_refused"])

    user = db.scalars(select(User).where(User.email == logged_in)).one()
    saved = get_settings(db, user.id)
    assert refused() is False
    saved.refused_address = logged_in
    db.commit()
    assert refused() is True

    client.patch("/settings/notifications", json={"email_enabled": False})
    client.patch("/settings/notifications", json={"email_enabled": True})
    assert refused() is False

    saved.refused_address = logged_in
    user.email = f"new-{logged_in}"
    db.commit()
    assert refused() is False


def test_old_code_is_not_sent(db: Session, user: User, delivered: Delivered) -> None:
    code = add(db, user, "code")
    code.created_at -= timedelta(hours=1, minutes=1)
    db.commit()
    emails.send_waiting()

    assert delivered == []
    assert (code.state, code.body) == ("failed", None)


@pytest.mark.parametrize("error", [ValueError(), IndexError()])
def test_email_that_cannot_be_built_does_not_stop_the_next(
    db: Session, user: User, monkeypatch: pytest.MonkeyPatch, error: Exception
) -> None:
    broken = add(db, user, "code", "broken")
    good = add(db, user, "code", "good")

    def send(to: str, subject: str, body: str, key: str = "") -> None:
        if body == "broken":
            raise error

    monkeypatch.setattr(emails, "send_email", send)
    emails.send_waiting()
    db.expire_all()

    assert (broken.state, broken.attempts) == ("waiting", 1)
    assert good.state == "sent"


def test_signup_code_is_sent_at_once_without_the_queue(
    client: TestClient, delivered: Delivered, outbox: list[tuple[str, str, str]], email: str
) -> None:
    code = sign_up(client, outbox, email)

    [(to, _, body, _)] = delivered
    assert to == email
    assert code in body


def test_signup_code_waits_when_email_is_down(
    client: TestClient,
    db: Session,
    outbox: list[tuple[str, str, str]],
    queued: list[float | None],
    email: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fail_with(monkeypatch, ConnectionRefusedError())
    code = sign_up(client, outbox, email)

    assert db.scalars(select(Email.state)).all() == ["waiting"]
    assert queued[0] is not None and 50 < queued[0] <= 60
    assert verify(client, email, code).status_code == 200
    assert log_in(client, email).status_code == 200


def test_signup_is_refused_when_no_code_can_be_sent(
    client: TestClient, db: Session, email: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "email_daily_limit", 0)
    response = client.post("/auth/signup", json={"email": email, "password": PASSWORD})

    assert response.status_code == 503
    assert db.scalar(select(func.count()).select_from(User)) == 0


def test_email_another_sender_is_handling_does_not_restart_the_job_at_once(
    db: Session, user: User, monkeypatch: pytest.MonkeyPatch
) -> None:
    add(db, user)
    monkeypatch.setattr(emails, "_next_email", lambda *args: None)
    wait = emails.send_waiting()

    assert wait is not None and wait >= 5


def test_more_than_fits_in_one_run_continues_at_once(
    db: Session, user: User, monkeypatch: pytest.MonkeyPatch
) -> None:
    add(db, user)
    monkeypatch.setattr(emails, "SEND_SECONDS", 0)

    assert emails.send_waiting() == 0

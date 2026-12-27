import logging
import smtplib
from datetime import UTC, datetime, time, timedelta
from time import monotonic

from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session

from app.config import settings
from app.db import SessionLocal
from app.mailer import send_email
from app.models import Email, NotificationSettings, User
from app.redis_client import redis_client
from app.security import decrypt, encrypt

logger = logging.getLogger(__name__)

SEND_SECONDS = 20
CODE_LIFETIME = timedelta(hours=1)
RETRY_MINUTES = (1, 5, 30)
# The job plans its own next run only up to 15 minutes ahead, and a code lives for an hour.
CODE_RETRY_MINUTES = 5
QUOTA_KEY = "emails:quota_used_up"
# The quick retries, then one an hour for a day.
MAX_ATTEMPTS = len(RETRY_MINUTES) + 24


def add(
    db: Session,
    user_id: int,
    kind: str,
    subject: str,
    body: str,
    covers_from: datetime | None = None,
    to_address: str | None = None,
) -> None:
    now = datetime.now(UTC)
    db.add(
        Email(
            user_id=user_id,
            kind=kind,
            subject=subject,
            # A code would otherwise sit in the database, and its backups, in plain text.
            body=encrypt(body),
            covers_from=covers_from,
            to_address=to_address,
            next_try_at=now,
            created_at=now,
        )
    )


def drop_waiting(db: Session, user_id: int) -> None:
    """Drop what is about GitHub. A warning sent to a fixed address has to arrive anyway."""
    db.execute(
        delete(Email).where(
            Email.user_id == user_id,
            Email.state == "waiting",
            Email.kind != "code",
            Email.to_address.is_(None),
        )
    )


def codes_left(db: Session) -> bool:
    return not redis_client.exists(QUOTA_KEY) and _sent_today(db) < settings.email_daily_limit


def drop_waiting_kinds(db: Session, user_id: int, *kinds: str) -> None:
    db.execute(
        delete(Email).where(
            Email.user_id == user_id, Email.state == "waiting", Email.kind.in_(kinds)
        )
    )


def can_mail(db: Session, saved: NotificationSettings) -> bool:
    return saved.email_enabled and not is_refused(db, saved)


def is_refused(db: Session, saved: NotificationSettings) -> bool:
    """The mail server refused this address. A new address gets a new chance."""
    if saved.refused_address is None:
        return False
    return saved.refused_address == db.scalar(select(User.email).where(User.id == saved.user_id))


def send_waiting(kind: str | None = None) -> float | None:
    """Send what is due. Returns the seconds until the next try, or None if nothing waits."""
    stop_at = monotonic() + SEND_SECONDS
    with SessionLocal() as db:
        _drop_old_codes(db)
        while monotonic() < stop_at:
            _apply_daily_limit(db)
            email = _next_email(db, kind)
            if email is None:
                # An email that is still due is being sent by another process right now.
                return _seconds_until_next(db, kind, at_least=5)
            _send(db, email)
            db.commit()
        return _seconds_until_next(db, kind, at_least=0)


def _next_email(db: Session, kind: str | None) -> Email | None:
    query = select(Email).where(Email.state == "waiting", Email.next_try_at <= datetime.now(UTC))
    if kind:
        query = query.where(Email.kind == kind)
    return db.scalar(
        query.order_by((Email.kind == "code").desc(), Email.created_at, Email.id)
        .limit(1)
        .with_for_update(skip_locked=True)
    )


def _send(db: Session, email: Email) -> None:
    own_address = select(User.email).where(User.id == email.user_id)
    to = email.to_address or db.scalars(own_address).one()
    # The same key for every try, so an email that did arrive isn't sent twice.
    key = f"{email.id}-{int(email.created_at.timestamp())}"
    try:
        send_email(to, email.subject, decrypt(email.body or ""), key)
    # Anything else would leave this email first in line and stop all others.
    except Exception as error:
        _handle_failure(db, email, to, error)
        return
    email.state, email.sent_at, email.body = "sent", datetime.now(UTC), None


def _handle_failure(db: Session, email: Email, to: str, error: Exception) -> None:
    logger.warning("Email %s was not sent: %s", email.id, type(error).__name__)
    now = datetime.now(UTC)
    email.attempts += 1
    if _is_refused_address(error):
        email.state, email.body = "failed", None
        if email.kind != "code" and email.to_address is None:
            db.execute(
                update(NotificationSettings)
                .where(NotificationSettings.user_id == email.user_id)
                .values(refused_address=to)
            )
    elif _is_quota(error):
        email.next_try_at = _tomorrow(now)
        midnight = datetime.combine(now.date() + timedelta(days=1), time(), UTC)
        redis_client.set(QUOTA_KEY, "1", ex=max(1, int((midnight - now).total_seconds())))
    elif email.attempts >= MAX_ATTEMPTS:
        email.state, email.body = "failed", None
    else:
        quick = email.attempts <= len(RETRY_MINUTES)
        minutes = RETRY_MINUTES[email.attempts - 1] if quick else 60
        if email.kind == "code":
            minutes = min(minutes, CODE_RETRY_MINUTES)
        email.next_try_at = now + timedelta(minutes=minutes)


def _is_refused_address(error: Exception) -> bool:
    return isinstance(error, smtplib.SMTPRecipientsRefused) and all(
        code >= 500 and b"quota" not in message.lower()
        for code, message in error.recipients.values()
    )


def _is_quota(error: Exception) -> bool:
    return "quota" in str(error).lower()


def _drop_old_codes(db: Session) -> None:
    db.execute(
        update(Email)
        .where(
            Email.kind == "code",
            Email.state == "waiting",
            Email.created_at < datetime.now(UTC) - CODE_LIFETIME,
        )
        .values(state="failed", body=None)
    )


def _apply_daily_limit(db: Session) -> None:
    now = datetime.now(UTC)
    sent = _sent_today(db)
    if sent < settings.email_daily_limit - settings.email_code_reserve:
        return
    late = update(Email).where(Email.state == "waiting", Email.next_try_at <= now)
    if sent < settings.email_daily_limit:
        # A warning to a fixed address is as urgent as a code.
        late = late.where(Email.kind != "code", Email.to_address.is_(None))
    db.execute(late.values(next_try_at=_tomorrow(now)))


def _sent_today(db: Session) -> int:
    midnight = datetime.combine(datetime.now(UTC).date(), time(), UTC)
    return db.scalar(select(func.count()).where(Email.sent_at >= midnight)) or 0


def _tomorrow(now: datetime) -> datetime:
    return datetime.combine(now.date() + timedelta(days=1), time(0, 5), UTC)


def _seconds_until_next(db: Session, kind: str | None, at_least: float) -> float | None:
    query = select(func.min(Email.next_try_at)).where(Email.state == "waiting")
    if kind:
        query = query.where(Email.kind == kind)
    due_at = db.scalar(query)
    db.commit()
    if due_at is None:
        return None
    return max(at_least, (due_at - datetime.now(UTC)).total_seconds())

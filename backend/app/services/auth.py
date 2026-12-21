from datetime import UTC, datetime, timedelta
from smtplib import SMTPException

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.mailer import send_email
from app.models import AuthToken, User
from app.ratelimit import allow_attempt, clear_attempts
from app.security import generate_code, hash_password, hash_token, verify_password

VERIFY_CODE_LIFETIME = timedelta(hours=1)


class EmailTakenError(Exception):
    pass


class EmailNotSentError(Exception):
    pass


class InvalidCodeError(Exception):
    pass


class InvalidLoginError(Exception):
    pass


class EmailNotVerifiedError(Exception):
    pass


class TooManyAttemptsError(Exception):
    pass


def sign_up(db: Session, email: str, password: str) -> User:
    user = User(email=email, password_hash=hash_password(password))
    db.add(user)
    # The unique index decides, so two sign-ups at the same moment can't both succeed.
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise EmailTakenError from None

    _send_verify_code(db, user)
    return user


def _send_verify_code(db: Session, user: User) -> None:
    code = generate_code()
    db.add(
        AuthToken(
            user_id=user.id,
            type="verify",
            token_hash=hash_token(code),
            expires_at=datetime.now(UTC) + VERIFY_CODE_LIFETIME,
        )
    )
    # Saved only after the email goes out, so a mail failure doesn't lose an account or a code.
    try:
        send_email(
            user.email,
            "Confirm your email",
            f"Your GitHub Tracker confirmation code is {code}\n\nIt expires in 1 hour.",
        )
    except (SMTPException, OSError):
        db.rollback()
        raise EmailNotSentError from None
    db.commit()


def resend_verify_code(db: Session, email: str) -> None:
    if not allow_attempt(f"resend:{email}"):
        raise TooManyAttemptsError

    user = db.scalar(select(User).where(User.email == email).with_for_update())
    if user is None or user.email_verified:
        return
    db.execute(
        update(AuthToken)
        .where(
            AuthToken.user_id == user.id,
            AuthToken.type == "verify",
            AuthToken.used_at.is_(None),
        )
        .values(used_at=datetime.now(UTC))
    )
    _send_verify_code(db, user)


def verify_email(db: Session, email: str, code: str) -> User:
    attempts_key = f"verify_fail:{email}"
    if not allow_attempt(attempts_key):
        raise TooManyAttemptsError

    now = datetime.now(UTC)
    row = db.execute(
        select(User, AuthToken)
        .join(AuthToken, AuthToken.user_id == User.id)
        .where(
            User.email == email,
            AuthToken.type == "verify",
            AuthToken.token_hash == hash_token(code),
            AuthToken.used_at.is_(None),
            AuthToken.expires_at > now,
        )
        .with_for_update()
    ).first()
    if row is None:
        raise InvalidCodeError

    user, token = row._tuple()
    token.used_at = now
    user.email_verified = True
    db.commit()
    clear_attempts(attempts_key)
    return user


def log_in(db: Session, email: str, password: str) -> User:
    attempts_key = f"login_fail:{email}"
    if not allow_attempt(attempts_key):
        raise TooManyAttemptsError

    user = db.scalar(select(User).where(User.email == email))
    if not verify_password(password, user.password_hash if user else None) or user is None:
        raise InvalidLoginError
    clear_attempts(attempts_key)
    if not user.email_verified:
        raise EmailNotVerifiedError
    return user

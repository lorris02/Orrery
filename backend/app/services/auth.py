from datetime import UTC, datetime, timedelta
from smtplib import SMTPException

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.mailer import send_email
from app.models import AuthToken, User
from app.ratelimit import allow_attempt, clear_attempts
from app.security import generate_code, hash_password, hash_token

VERIFY_CODE_LIFETIME = timedelta(hours=1)


class EmailTakenError(Exception):
    pass


class EmailNotSentError(Exception):
    pass


class InvalidCodeError(Exception):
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

    code = generate_code()
    db.add(
        AuthToken(
            user_id=user.id,
            type="verify",
            token_hash=hash_token(code),
            expires_at=datetime.now(UTC) + VERIFY_CODE_LIFETIME,
        )
    )
    # Saved only after the email goes out, so a mail failure doesn't leave an unusable account.
    try:
        send_email(
            email,
            "Confirm your email",
            f"Your GitHub Tracker confirmation code is {code}\n\nIt expires in 1 hour.",
        )
    except (SMTPException, OSError):
        db.rollback()
        raise EmailNotSentError from None
    db.commit()
    return user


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

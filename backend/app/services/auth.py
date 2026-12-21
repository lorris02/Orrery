from datetime import UTC, datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import AuthToken, User
from app.ratelimit import allow_attempt, clear_attempts, give_back_attempt
from app.security import generate_code, hash_password, hash_token, verify_password
from app.services import emails
from app.services.errors import ServerBusyError, TooManyAttemptsError

CODE_LIFETIME = timedelta(hours=1)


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


def _require_codes(db: Session) -> None:
    if not emails.codes_left(db):
        raise EmailNotSentError


def sign_up(db: Session, email: str, password: str) -> User:
    _require_codes(db)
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
    _send_code(db, user, "verify", "Confirm your email", "confirmation")


def _send_code(db: Session, user: User, token_type: str, subject: str, code_name: str) -> None:
    now = datetime.now(UTC)
    db.execute(
        update(AuthToken)
        .where(
            AuthToken.user_id == user.id,
            AuthToken.type == token_type,
            AuthToken.used_at.is_(None),
        )
        .values(used_at=now)
    )
    code = generate_code()
    db.add(
        AuthToken(
            user_id=user.id,
            type=token_type,
            token_hash=hash_token(code),
            expires_at=now + CODE_LIFETIME,
        )
    )
    emails.add(
        db,
        user.id,
        "code",
        subject,
        f"Your GitHub Tracker {code_name} code is {code}\n\nIt expires in 1 hour.",
    )
    db.commit()


def _use_code(db: Session, email: str, token_type: str, code: str) -> User:
    now = datetime.now(UTC)
    row = db.execute(
        select(User, AuthToken)
        .join(AuthToken, AuthToken.user_id == User.id)
        .where(
            User.email == email,
            AuthToken.type == token_type,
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
    return user


def resend_verify_code(db: Session, email: str) -> None:
    if not allow_attempt(f"resend:{email}"):
        raise TooManyAttemptsError
    # Checked before the user is looked up, so the answer doesn't show who has an account.
    _require_codes(db)

    user = db.scalar(select(User).where(User.email == email).with_for_update())
    if user is not None and not user.email_verified:
        _send_verify_code(db, user)


def verify_email(db: Session, email: str, code: str) -> User:
    attempts_key = f"verify_fail:{email}"
    if not allow_attempt(attempts_key):
        raise TooManyAttemptsError

    user = _use_code(db, email, "verify", code)
    user.email_verified = True
    db.commit()
    clear_attempts(attempts_key)
    return user


def request_password_reset(db: Session, email: str) -> None:
    if not allow_attempt(f"reset_request:{email}"):
        raise TooManyAttemptsError
    _require_codes(db)

    user = db.scalar(select(User).where(User.email == email).with_for_update())
    if user is not None:
        _send_code(db, user, "reset", "Reset your password", "password reset")


def reset_password(db: Session, email: str, code: str, password: str) -> None:
    attempts_key = f"reset_fail:{email}"
    if not allow_attempt(attempts_key):
        raise TooManyAttemptsError

    user = _use_code(db, email, "reset", code)
    user.password_hash = hash_password(password)
    # The code came from the user's inbox, which is the same proof email confirmation asks for.
    user.email_verified = True
    db.commit()
    clear_attempts(attempts_key)
    clear_attempts(f"login_fail:{email}")


def log_in(db: Session, email: str, password: str) -> User:
    attempts_key = f"login_fail:{email}"
    if not allow_attempt(attempts_key):
        raise TooManyAttemptsError

    user = db.scalar(select(User).where(User.email == email))
    # Gives the database connection back while this login waits for its turn.
    db.commit()
    try:
        matches, new_hash = verify_password(password, user.password_hash if user else None)
    except ServerBusyError:
        give_back_attempt(attempts_key)
        raise
    if not matches or user is None:
        raise InvalidLoginError
    if new_hash:
        user.password_hash = new_hash
        db.commit()
    clear_attempts(attempts_key)
    if not user.email_verified:
        raise EmailNotVerifiedError
    return user

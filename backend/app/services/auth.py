from datetime import UTC, datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError, InvalidRequestError
from sqlalchemy.orm import Session

from app.config import settings
from app.models import AuthToken, User
from app.ratelimit import Guesses, allow_attempt, clear_attempts
from app.security import generate_code, hash_password, hash_token, verify_password
from app.services import emails, sessions
from app.services.breaches import LeakedPasswordError, refuse_leaked
from app.services.errors import ServerBusyError, TooManyAttemptsError, WrongPasswordError

CODE_LIFETIME = timedelta(hours=1)
# In 15 minutes, by all visitors together. A code has 6 digits, so it allows fewer.
LOGINS_PER_ACCOUNT = 50
CODES_PER_ACCOUNT = 20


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


def _login_guesses(email: str, visitor: str | None) -> Guesses:
    return Guesses(f"login_fail:{email}", visitor, LOGINS_PER_ACCOUNT)


def _require_codes(db: Session) -> None:
    if not emails.codes_left(db):
        raise EmailNotSentError


def sign_up(db: Session, email: str, password: str) -> User:
    refuse_leaked(password)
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


def _send_code(
    db: Session,
    user: User,
    token_type: str,
    subject: str,
    code_name: str,
    new_email: str | None = None,
) -> None:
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
    # Only the newest code works, so an older email that is still waiting would mislead.
    emails.drop_waiting_kinds(db, user.id, "code")
    code = generate_code()
    db.add(
        AuthToken(
            user_id=user.id,
            type=token_type,
            token_hash=hash_token(code),
            new_email=new_email,
            expires_at=now + CODE_LIFETIME,
        )
    )
    emails.add(
        db,
        user.id,
        "code",
        subject,
        f"Your Orrery {code_name} code is {code}\n\n"
        "Enter it in Orrery within 1 hour. If you didn't ask for it, ignore this email "
        "and don't share the code.",
        to_address=new_email,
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


def verify_email(db: Session, email: str, code: str, visitor: str | None) -> User:
    guesses = Guesses(f"verify_fail:{email}", visitor, CODES_PER_ACCOUNT)
    if not guesses.allow():
        raise TooManyAttemptsError

    user = _use_code(db, email, "verify", code)
    user.email_verified = True
    db.commit()
    guesses.clear()
    return user


def request_password_reset(db: Session, email: str) -> None:
    if not allow_attempt(f"reset_request:{email}"):
        raise TooManyAttemptsError
    _require_codes(db)

    user = db.scalar(select(User).where(User.email == email).with_for_update())
    if user is not None:
        _send_code(db, user, "reset", "Reset your password", "password reset")


def reset_password(db: Session, email: str, code: str, password: str, visitor: str | None) -> None:
    guesses = Guesses(f"reset_fail:{email}", visitor, CODES_PER_ACCOUNT)
    if not guesses.allow():
        raise TooManyAttemptsError

    try:
        refuse_leaked(password)
    except LeakedPasswordError:
        guesses.give_back()
        raise
    user = _use_code(db, email, "reset", code)
    user.password_hash = hash_password(password)
    sessions.end_all(db, user)
    # The code came from the user's inbox, which is the same proof email confirmation asks for.
    user.email_verified = True
    db.commit()
    guesses.clear()
    _login_guesses(email, visitor).clear()


def log_in(db: Session, email: str, password: str, visitor: str | None) -> User:
    """The user row stays locked until the caller has started the session."""
    guesses = _login_guesses(email, visitor)
    if not guesses.allow():
        raise TooManyAttemptsError

    user = db.scalar(select(User).where(User.email == email))
    checked = user.password_hash if user else None
    # Gives the database connection back while this login waits for its turn.
    db.commit()
    try:
        matches, new_hash = verify_password(password, checked)
    except ServerBusyError:
        guesses.give_back()
        raise
    if not matches or user is None or not _is_unchanged(db, user, email, checked):
        raise InvalidLoginError
    if new_hash:
        user.password_hash = new_hash
    guesses.clear()
    if not user.email_verified:
        raise EmailNotVerifiedError
    return user


def _is_unchanged(db: Session, user: User, email: str, password_hash: str | None) -> bool:
    """Checking a password takes a while, and a reset or change can finish in the meantime."""
    try:
        db.refresh(user, with_for_update=True)
    except InvalidRequestError:
        return False
    return user.email == email and user.password_hash == password_hash


def check_password(user: User, password: str, visitor: str | None) -> None:
    # Shares the login counter, so this can't be used to guess more passwords than login allows.
    guesses = _login_guesses(user.email, visitor)
    if not guesses.allow():
        raise TooManyAttemptsError
    try:
        matches, _ = verify_password(password, user.password_hash)
    except ServerBusyError:
        guesses.give_back()
        raise
    if not matches:
        raise WrongPasswordError
    guesses.clear()


def change_password(db: Session, user: User, current: str, new: str, visitor: str | None) -> None:
    email, checked = user.email, user.password_hash
    check_password(user, current, visitor)
    refuse_leaked(new)
    new_hash = hash_password(new)
    if not _is_unchanged(db, user, email, checked):
        raise WrongPasswordError
    user.password_hash = new_hash
    sessions.end_all(db, user)
    db.commit()


def request_email_change(
    db: Session, user: User, email: str, password: str, visitor: str | None
) -> None:
    if not allow_attempt(f"email_request:{user.email}"):
        raise TooManyAttemptsError
    check_password(user, password, visitor)
    _require_codes(db)
    if db.scalar(select(User.id).where(User.email == email)):
        raise EmailTakenError
    _send_code(db, user, "email", "Confirm your new email", "email change", new_email=email)


def confirm_email_change(db: Session, user: User, code: str) -> None:
    attempts_key = f"email_fail:{user.email}"
    if not allow_attempt(attempts_key):
        raise TooManyAttemptsError
    now = datetime.now(UTC)
    new_email = db.scalar(
        select(AuthToken.new_email)
        .where(
            AuthToken.user_id == user.id,
            AuthToken.type == "email",
            AuthToken.token_hash == hash_token(code),
            AuthToken.used_at.is_(None),
            AuthToken.expires_at > now,
        )
        .with_for_update()
    )
    if new_email is None:
        raise InvalidCodeError

    old_email = user.email
    # The unique index decides, because someone can sign up with the address in the meantime.
    try:
        db.execute(update(User).where(User.id == user.id).values(email=new_email))
    except IntegrityError:
        db.rollback()
        raise EmailTakenError from None
    # Every code, because a reset code in the old inbox would still open the account.
    db.execute(
        update(AuthToken)
        .where(AuthToken.user_id == user.id, AuthToken.used_at.is_(None))
        .values(used_at=now)
    )
    sessions.end_all(db, user)
    emails.add(
        db,
        user.id,
        "notice",
        "Your email was changed",
        "The email address of your Orrery account was changed, so this address won't get "
        "any more emails from Orrery.\n\n"
        f"If you didn't do this, get in touch right away: {settings.frontend_url}/contact",
        to_address=old_email,
    )
    db.commit()
    db.refresh(user)
    clear_attempts(attempts_key)

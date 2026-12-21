from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.models import User
from app.ratelimit import allow_attempt, clear_attempts, give_back_attempt
from app.security import verify_password
from app.services import github
from app.services.errors import ServerBusyError, TooManyAttemptsError


class WrongPasswordError(Exception):
    pass


def delete_account(db: Session, user: User, password: str) -> None:
    # Shares the login counter, so this can't be used to guess more passwords than login allows.
    attempts_key = f"login_fail:{user.email}"
    if not allow_attempt(attempts_key):
        raise TooManyAttemptsError
    try:
        matches, _ = verify_password(password, user.password_hash)
    except ServerBusyError:
        give_back_attempt(attempts_key)
        raise
    if not matches:
        raise WrongPasswordError
    clear_attempts(attempts_key)

    github.disconnect(db, user)
    # The database deletes everything that belongs to the user with it.
    db.execute(delete(User).where(User.id == user.id))
    db.commit()

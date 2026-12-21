from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import User
from app.security import hash_password


class EmailTakenError(Exception):
    pass


def sign_up(db: Session, email: str, password: str) -> User:
    user = User(email=email, password_hash=hash_password(password))
    db.add(user)
    # The unique index decides, so two sign-ups at the same moment can't both succeed.
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise EmailTakenError from None
    return user

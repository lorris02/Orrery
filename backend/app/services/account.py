from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.models import User
from app.services import auth, github


def delete_account(db: Session, user: User, password: str) -> None:
    auth.check_password(user, password)
    github.disconnect(db, user)
    # The database deletes everything that belongs to the user with it.
    db.execute(delete(User).where(User.id == user.id))
    db.commit()

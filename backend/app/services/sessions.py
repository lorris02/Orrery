import secrets
from datetime import UTC, datetime, timedelta

import jwt
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import LoginSession, User
from app.security import hash_token

LIFETIME = timedelta(days=7)
ALGORITHM = "HS256"


def start(db: Session, user: User) -> str:
    session_id = secrets.token_urlsafe(32)
    expires_at = datetime.now(UTC) + LIFETIME
    db.add(LoginSession(id_hash=hash_token(session_id), user_id=user.id, expires_at=expires_at))
    db.commit()
    return jwt.encode(
        {"sid": session_id, "exp": expires_at},
        settings.jwt_secret.get_secret_value(),
        algorithm=ALGORITHM,
    )


def _id_hash(token: str) -> str | None:
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret.get_secret_value(),
            algorithms=[ALGORITHM],
            options={"require": ["sid", "exp"]},
        )
    except jwt.InvalidTokenError:
        return None
    return hash_token(str(payload["sid"]))


def find_user(db: Session, token: str) -> User | None:
    id_hash = _id_hash(token)
    if id_hash is None:
        return None
    return db.scalar(
        select(User)
        .join(LoginSession, LoginSession.user_id == User.id)
        .where(LoginSession.id_hash == id_hash, LoginSession.expires_at > datetime.now(UTC))
    )


def end(db: Session, token: str) -> None:
    db.execute(delete(LoginSession).where(LoginSession.id_hash == _id_hash(token)))
    db.commit()


def end_all(db: Session, user: User) -> None:
    # The caller commits, so the sessions end together with the change that ends them.
    db.execute(delete(LoginSession).where(LoginSession.user_id == user.id))

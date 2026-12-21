import hashlib
import secrets
from datetime import UTC, datetime, timedelta

import jwt
from cryptography.fernet import Fernet
from pwdlib import PasswordHash
from sqlalchemy.orm import Session

from app.config import settings
from app.models import User

ACCESS_TOKEN_LIFETIME = timedelta(days=7)
JWT_ALGORITHM = "HS256"

_password_hash = PasswordHash.recommended()
_dummy_hash = _password_hash.hash(secrets.token_urlsafe())


_fernet = Fernet(settings.encryption_key.get_secret_value())


def encrypt(value: str) -> str:
    return _fernet.encrypt(value.encode()).decode()


def decrypt(value: str) -> str:
    return _fernet.decrypt(value.encode()).decode()


def hash_password(password: str) -> str:
    return _password_hash.hash(password)


def verify_password(password: str, password_hash: str | None) -> bool:
    # Checking a dummy hash keeps the response time the same when there is no account.
    matches = _password_hash.verify(password, password_hash or _dummy_hash)
    return matches and password_hash is not None


def _password_fingerprint(user: User) -> str:
    return hash_token(user.password_hash or "")


def create_access_token(user: User) -> str:
    # Tying the token to the password hash logs out old sessions when the password changes.
    return jwt.encode(
        {
            "sub": str(user.id),
            "exp": datetime.now(UTC) + ACCESS_TOKEN_LIFETIME,
            "pwd": _password_fingerprint(user),
        },
        settings.jwt_secret.get_secret_value(),
        algorithm=JWT_ALGORITHM,
    )


def get_token_user(db: Session, token: str) -> User | None:
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret.get_secret_value(),
            algorithms=[JWT_ALGORITHM],
            options={"require": ["sub", "exp", "pwd"]},
        )
        user = db.get(User, int(payload["sub"]))
    except (jwt.InvalidTokenError, ValueError):
        return None
    if user is None or payload["pwd"] != _password_fingerprint(user):
        return None
    return user


def generate_code() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()

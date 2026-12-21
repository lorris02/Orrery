import hashlib
import secrets
import threading
from collections.abc import Iterator
from contextlib import contextmanager

from cryptography.fernet import Fernet
from pwdlib import PasswordHash
from pwdlib.hashers.argon2 import Argon2Hasher

from app.config import settings
from app.services.errors import ServerBusyError

HASH_WAIT_SECONDS = 10

# OWASP's lowest Argon2id setting: the free server has 512 MB for everything.
PASSWORD_HASHER = Argon2Hasher(time_cost=2, memory_cost=19456, parallelism=1)
_password_hash = PasswordHash([PASSWORD_HASHER])
# Each check needs memory and a full CPU, so a crowd logging in could stop the server.
_hash_slots = threading.BoundedSemaphore(2)
_dummy_hash = _password_hash.hash(secrets.token_urlsafe())


_fernet = Fernet(settings.encryption_key.get_secret_value())


def encrypt(value: str) -> str:
    return _fernet.encrypt(value.encode()).decode()


def decrypt(value: str) -> str:
    return _fernet.decrypt(value.encode()).decode()


@contextmanager
def _hash_slot() -> Iterator[None]:
    if not _hash_slots.acquire(timeout=HASH_WAIT_SECONDS):
        raise ServerBusyError
    try:
        yield
    finally:
        _hash_slots.release()


def hash_password(password: str) -> str:
    with _hash_slot():
        return _password_hash.hash(password)


def verify_password(password: str, password_hash: str | None) -> tuple[bool, str | None]:
    # Checking a dummy hash keeps the response time the same when there is no account.
    with _hash_slot():
        matches, new_hash = _password_hash.verify_and_update(password, password_hash or _dummy_hash)
    if password_hash is None:
        return False, None
    return matches, new_hash


def generate_code() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()

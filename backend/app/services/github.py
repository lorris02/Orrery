import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from urllib.parse import urlencode

import httpx2
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import settings
from app.models import GithubAccount, User
from app.redis_client import redis_client
from app.security import encrypt

AUTHORIZE_URL = "https://github.com/login/oauth/authorize"
TOKEN_URL = "https://github.com/login/oauth/access_token"
API_URL = "https://api.github.com"
STATE_LIFETIME_SECONDS = 10 * 60


class GithubError(Exception):
    pass


class GithubAccountTakenError(Exception):
    pass


@dataclass(repr=False)
class Tokens:
    access_token: str
    refresh_token: str | None
    expires_at: datetime | None


def new_client() -> httpx2.Client:
    return httpx2.Client(timeout=10)


def start_connection(user: User) -> str:
    # The state proves the callback belongs to a connection this user started.
    state = secrets.token_urlsafe(32)
    redis_client.set(f"github_state:{state}", user.id, ex=STATE_LIFETIME_SECONDS)
    query = urlencode({"client_id": settings.github_client_id, "state": state})
    return f"{AUTHORIZE_URL}?{query}"


def use_state(user: User, state: str) -> bool:
    return redis_client.getdel(f"github_state:{state}") == str(user.id)


def finish_connection(db: Session, user: User, code: str) -> None:
    try:
        with new_client() as client:
            tokens = _exchange_code(client, code)
            profile = _get_profile(client, tokens.access_token)
            github_user_id, username = int(profile["id"]), str(profile["login"])
    except (httpx2.HTTPError, KeyError, TypeError, ValueError):
        raise GithubError from None

    account = get_account(db, user)
    if account is None:
        account = GithubAccount(user_id=user.id)
        db.add(account)
    account.github_user_id = github_user_id
    account.username = username
    account.access_token = encrypt(tokens.access_token)
    account.refresh_token = encrypt(tokens.refresh_token) if tokens.refresh_token else None
    account.token_expires_at = tokens.expires_at
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise GithubAccountTakenError from None


def get_account(db: Session, user: User) -> GithubAccount | None:
    return db.scalar(select(GithubAccount).where(GithubAccount.user_id == user.id))


def _exchange_code(client: httpx2.Client, code: str) -> Tokens:
    response = client.post(
        TOKEN_URL,
        headers={"Accept": "application/json"},
        data={
            "client_id": settings.github_client_id,
            "client_secret": settings.github_client_secret.get_secret_value(),
            "code": code,
        },
    )
    response.raise_for_status()
    # GitHub reports a bad code with status 200 and no access_token, which raises KeyError here.
    body = response.json()
    expires_in = body.get("expires_in")
    return Tokens(
        access_token=body["access_token"],
        refresh_token=body.get("refresh_token"),
        expires_at=datetime.now(UTC) + timedelta(seconds=int(expires_in)) if expires_in else None,
    )


def _get_profile(client: httpx2.Client, access_token: str) -> dict[str, str | int]:
    response = client.get(
        f"{API_URL}/user",
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {access_token}",
        },
    )
    response.raise_for_status()
    profile: dict[str, str | int] = response.json()
    return profile

import json
import logging
import secrets
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Any
from urllib.parse import urlencode, urlsplit

import httpx2
from cryptography.fernet import InvalidToken
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import settings
from app.models import GithubAccount, Notification, User
from app.redis_client import redis_client
from app.security import decrypt, encrypt
from app.services import emails

logger = logging.getLogger(__name__)

AUTHORIZE_URL = "https://github.com/login/oauth/authorize"
INSTALL_URL = "https://github.com/apps/{}/installations/new"
TOKEN_URL = "https://github.com/login/oauth/access_token"
API_URL = "https://api.github.com"
STATE_LIFETIME_SECONDS = 10 * 60
OFFER_SECONDS = 10 * 60
OFFER_KEY = "github_move"
RENEW_BEFORE = timedelta(minutes=5)
PAGE_SIZE = 100
# Scheduled checks leave this many requests per hour for what the user does in the app.
CHECK_RESERVE = 500


NO_ACCESS = (
    httpx2.codes.FORBIDDEN,
    httpx2.codes.NOT_FOUND,
    httpx2.codes.UNAVAILABLE_FOR_LEGAL_REASONS,
)


class GithubError(Exception):
    pass


class GithubRateLimitError(GithubError):
    def __init__(self, retry_at: datetime | None = None) -> None:
        super().__init__()
        now = datetime.now(UTC)
        # GitHub can name a time in the past or one that is far away.
        wanted = retry_at or now + timedelta(hours=1)
        self.retry_at = min(max(wanted, now + timedelta(minutes=1)), now + timedelta(days=1))


class GithubAccessError(GithubError):
    pass


class GithubAccessLostError(GithubError):
    """The saved access no longer works, so the user has to reconnect."""


class GithubAccountTakenError(Exception):
    pass


class GithubAccountChangedError(Exception):
    pass


@dataclass(repr=False)
class Tokens:
    access_token: str
    refresh_token: str | None
    expires_at: datetime | None


@dataclass(repr=False)
class Offer:
    """A GitHub account that another user has, with the proof that this user can sign in to it."""

    github_user_id: int
    tokens: Tokens


@dataclass
class Profile:
    github_user_id: int
    username: str
    followers: int
    name: str | None
    bio: str | None
    location: str | None
    company: str | None
    website: str | None
    created_at: datetime | None
    following: int | None
    public_repos: int | None


@dataclass
class PublicRepo:
    github_repo_id: int
    name: str
    description: str | None
    language: str | None
    stars: int
    forks: int
    pushed_at: datetime | None


@dataclass
class TrafficDay:
    views: int = 0
    unique_views: int = 0
    clones: int = 0
    unique_clones: int = 0


@dataclass
class Referrer:
    referrer: str
    count: int
    uniques: int


@dataclass
class Traffic:
    days: dict[date, TrafficDay]
    referrers: list[Referrer]


def new_client() -> httpx2.Client:
    return httpx2.Client(timeout=10)


def start_connection(user: User) -> str:
    # The state proves the callback belongs to a connection this user started.
    state = secrets.token_urlsafe(32)
    redis_client.set(f"github_state:{state}", user.id, ex=STATE_LIFETIME_SECONDS)
    query = urlencode(
        {
            "client_id": settings.github_client_id,
            "redirect_uri": f"{settings.api_url}/github/callback",
            "state": state,
        }
    )
    return f"{AUTHORIZE_URL}?{query}"


def use_state(user: User, state: str) -> bool:
    return redis_client.getdel(f"github_state:{state}") == str(user.id)


def finish_connection(db: Session, user: User, code: str) -> GithubAccount:
    try:
        with new_client() as client:
            tokens = _request_tokens(client, {"code": code})
            profile = get_profile(client, tokens.access_token)
    except (httpx2.HTTPError, KeyError, TypeError, ValueError):
        raise GithubError from None

    account = get_account(db, user)
    if account is None:
        account = GithubAccount(user_id=user.id, github_user_id=profile.github_user_id)
        db.add(account)
    elif account.github_user_id != profile.github_user_id:
        # Its saved history belongs to the other account.
        raise GithubAccountChangedError
    save_profile(account, profile, datetime.now(UTC))
    if account.access_lost_at is not None:
        account.access_lost_at = None
        # It asks to reconnect, which just happened.
        emails.drop_waiting_kinds(db, user.id, "notice")
    _store_tokens(account, tokens)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        _keep_offer(user, profile, tokens)
        raise GithubAccountTakenError from None
    return account


def _keep_offer(user: User, profile: Profile, tokens: Tokens) -> None:
    offer = {
        "github_user_id": profile.github_user_id,
        "access_token": tokens.access_token,
        "refresh_token": tokens.refresh_token,
        "expires_at": tokens.expires_at.isoformat() if tokens.expires_at else None,
    }
    redis_client.set(f"{OFFER_KEY}:{user.id}", encrypt(json.dumps(offer)), ex=OFFER_SECONDS)


def get_offer(user: User, take: bool = False) -> Offer | None:
    key = f"{OFFER_KEY}:{user.id}"
    kept = redis_client.getdel(key) if take else redis_client.get(key)
    if not kept:
        return None
    try:
        offer = json.loads(decrypt(str(kept)))
    except InvalidToken:
        return None
    tokens = Tokens(offer["access_token"], offer["refresh_token"], _time(offer["expires_at"]))
    return Offer(offer["github_user_id"], tokens)


def use_offer(account: GithubAccount, offer: Offer) -> None:
    account.access_lost_at = None
    _store_tokens(account, offer.tokens)


def get_account(db: Session, user: User) -> GithubAccount | None:
    return db.scalar(select(GithubAccount).where(GithubAccount.user_id == user.id))


def disconnect(db: Session, user: User) -> None:
    account = get_account(db, user)
    if account is None:
        return
    try:
        token = get_access_token(db, account)
    except GithubError:
        token = None
    # The database deletes everything that belongs to the account with it.
    db.execute(delete(GithubAccount).where(GithubAccount.id == account.id))
    db.execute(delete(Notification).where(Notification.user_id == user.id))
    emails.drop_waiting(db, user.id)
    db.commit()
    if token:
        _revoke_access(token)


def find_installation(client: httpx2.Client, token: str, github_user_id: int) -> int | None:
    try:
        page = 1
        while True:
            response = _api_get(
                client,
                token,
                "/user/installations",
                params={"per_page": PAGE_SIZE, "page": page},
            )
            response.raise_for_status()
            found = response.json()["installations"]
            # The list also has the organizations this person works in.
            for item in found:
                owner = item["account"] or {}
                if owner.get("id") == github_user_id and not item.get("suspended_at"):
                    return int(item["id"])
            if not _has_next_page(response, found):
                return None
            page += 1
    except (httpx2.HTTPError, KeyError, TypeError, ValueError):
        raise GithubError from None


def _revoke_access(token: str) -> None:
    # The user's data is already gone, so a failure here only leaves the app listed on GitHub.
    try:
        with new_client() as client:
            client.request(
                "DELETE",
                f"{API_URL}/applications/{settings.github_client_id}/grant",
                auth=(
                    settings.github_client_id,
                    settings.github_client_secret.get_secret_value(),
                ),
                headers={"Accept": "application/vnd.github+json"},
                json={"access_token": token},
            ).raise_for_status()
    except httpx2.HTTPError as error:
        logger.warning("GitHub access was not revoked: %s", type(error).__name__)


def get_access_token(db: Session, account: GithubAccount) -> str:
    if not _needs_renewal(account):
        return _read_token(account.access_token)

    # A renewal token works once, so the lock stops two jobs from using the same one.
    db.refresh(account, with_for_update=True)
    if _needs_renewal(account):
        if account.refresh_token is None:
            raise GithubAccessLostError
        body = {"grant_type": "refresh_token", "refresh_token": _read_token(account.refresh_token)}
        try:
            with new_client() as client:
                _store_tokens(account, _request_tokens(client, body))
        except (httpx2.HTTPError, KeyError, TypeError, ValueError):
            raise GithubError from None
    db.commit()
    return _read_token(account.access_token)


def _read_token(saved: str) -> str:
    try:
        return decrypt(saved)
    except InvalidToken:
        # Saved with another encryption key, so only a new connection helps.
        raise GithubAccessLostError from None


def get_profile(client: httpx2.Client, token: str) -> Profile:
    try:
        response = _api_get(client, token, "/user")
        response.raise_for_status()
        body = response.json()
        return Profile(
            github_user_id=int(body["id"]),
            username=str(body["login"]),
            followers=int(body["followers"]),
            name=_text(body.get("name")),
            bio=_text(body.get("bio")),
            location=_text(body.get("location")),
            company=_text(body.get("company")),
            website=_web_link(body.get("blog")),
            created_at=_time(body.get("created_at")),
            following=body.get("following"),
            public_repos=body.get("public_repos"),
        )
    except (httpx2.HTTPError, KeyError, TypeError, ValueError):
        raise GithubError from None


def save_profile(account: GithubAccount, profile: Profile, read_at: datetime) -> None:
    account.username = profile.username
    account.name = profile.name
    account.bio = profile.bio
    account.location = profile.location
    account.company = profile.company
    account.website = profile.website
    account.github_created_at = profile.created_at
    account.following = profile.following
    account.public_repos = profile.public_repos
    account.checked_at = read_at


def avatar_url(github_user_id: int) -> str:
    return f"https://avatars.githubusercontent.com/u/{github_user_id}?v=4"


def _time(value: str | None) -> datetime | None:
    return datetime.fromisoformat(value) if value else None


def _text(value: object) -> str | None:
    return str(value or "").strip() or None


def _web_link(value: object) -> str | None:
    # GitHub accepts any text here, and the page turns it into a link.
    text = _text(value)
    if text is None:
        return None
    link = text if "://" in text else f"https://{text}"
    try:
        parts = urlsplit(link)
        valid = parts.scheme in ("http", "https") and "." in (parts.hostname or "")
        # Reading the port is what makes "javascript:..." fail.
        _ = parts.port
    except ValueError:
        return None
    return link if valid else None


def list_followers(
    client: httpx2.Client, token: str, username: str, reserve: int
) -> dict[int, str]:
    items = _get_all(client, token, f"/users/{username}/followers", {}, reserve)
    try:
        return {int(item["id"]): str(item["login"]) for item in items}
    except (KeyError, TypeError, ValueError):
        raise GithubError from None


def still_follows(client: httpx2.Client, token: str, follower: str, username: str) -> bool:
    try:
        response = _api_get(client, token, f"/users/{follower}/following/{username}")
        if response.status_code == httpx2.codes.NOT_FOUND:
            return False
        response.raise_for_status()
    except httpx2.HTTPError:
        raise GithubError from None
    return True


def list_public_repos(
    client: httpx2.Client, token: str, username: str, reserve: int = 0
) -> list[PublicRepo]:
    items = _get_all(client, token, f"/users/{username}/repos", {"type": "owner"}, reserve)
    try:
        repos = {
            item["id"]: PublicRepo(
                github_repo_id=item["id"],
                name=item["name"],
                description=item["description"],
                language=item["language"],
                stars=item["stargazers_count"],
                forks=item["forks_count"],
                pushed_at=_time(item.get("pushed_at")),
            )
            for item in items
            if not item["private"]
        }
    except (KeyError, TypeError, ValueError):
        raise GithubError from None
    return list(repos.values())


def _get_all(
    client: httpx2.Client, token: str, path: str, params: dict[str, str | int], reserve: int
) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    page = 1
    while True:
        try:
            response = _api_get(
                client, token, path, params={**params, "per_page": PAGE_SIZE, "page": page}
            )
            response.raise_for_status()
            batch = response.json()
            if not isinstance(batch, list):
                raise GithubError
            remaining = int(response.headers.get("x-ratelimit-remaining", reserve))
        except (httpx2.HTTPError, ValueError):
            raise GithubError from None
        if remaining < reserve:
            raise GithubRateLimitError(_allowed_again_at(response))
        items.extend(batch)
        if not _has_next_page(response, batch):
            return items
        page += 1


def _has_next_page(response: httpx2.Response, batch: Sequence[object]) -> bool:
    # A page can be shorter than asked although more follow, because GitHub leaves people out.
    return len(batch) >= PAGE_SIZE or (bool(batch) and "next" in response.links)


def get_traffic(client: httpx2.Client, token: str, username: str, repo: str) -> Traffic:
    path = f"/repos/{username}/{repo}/traffic"
    views = _get_traffic_part(client, token, f"{path}/views")
    clones = _get_traffic_part(client, token, f"{path}/clones")
    referrers = _get_traffic_part(client, token, f"{path}/popular/referrers")

    days: defaultdict[date, TrafficDay] = defaultdict(TrafficDay)
    try:
        for item in views["views"]:
            day = days[_day(item)]
            day.views, day.unique_views = item["count"], item["uniques"]
        for item in clones["clones"]:
            day = days[_day(item)]
            day.clones, day.unique_clones = item["count"], item["uniques"]
        return Traffic(
            days=dict(days),
            referrers=[
                Referrer(referrer=item["referrer"], count=item["count"], uniques=item["uniques"])
                for item in referrers
            ],
        )
    except (KeyError, TypeError, ValueError):
        raise GithubError from None


def _day(item: dict[str, Any]) -> date:
    return datetime.fromisoformat(item["timestamp"]).date()


def _get_traffic_part(client: httpx2.Client, token: str, path: str) -> Any:
    try:
        response = _api_get(client, token, path)
        remaining = int(response.headers.get("x-ratelimit-remaining", CHECK_RESERVE))
        # GitHub also uses 403 for its rate limits, so those are ruled out first.
        if remaining < CHECK_RESERVE or "retry-after" in response.headers:
            raise GithubRateLimitError(_allowed_again_at(response))
        if response.status_code in NO_ACCESS or response.is_redirect:
            raise GithubAccessError
        response.raise_for_status()
        return response.json()
    except (httpx2.HTTPError, ValueError):
        raise GithubError from None


def get_readme(client: httpx2.Client, token: str, username: str, repo: str) -> str | None:
    try:
        response = _api_get(
            client,
            token,
            f"/repos/{username}/{repo}/readme",
            accept="application/vnd.github.html+json",
        )
        if response.status_code in NO_ACCESS:
            return None
        response.raise_for_status()
    except httpx2.HTTPError:
        raise GithubError from None
    return response.text


def _allowed_again_at(response: httpx2.Response) -> datetime | None:
    try:
        if "retry-after" in response.headers:
            return datetime.now(UTC) + timedelta(seconds=int(response.headers["retry-after"]))
        if "x-ratelimit-reset" in response.headers:
            return datetime.fromtimestamp(int(response.headers["x-ratelimit-reset"]), UTC)
    except (ValueError, OverflowError, OSError):
        pass
    return None


def _needs_renewal(account: GithubAccount) -> bool:
    expires_at = account.token_expires_at
    return expires_at is not None and expires_at <= datetime.now(UTC) + RENEW_BEFORE


def _store_tokens(account: GithubAccount, tokens: Tokens) -> None:
    account.access_token = encrypt(tokens.access_token)
    account.refresh_token = encrypt(tokens.refresh_token) if tokens.refresh_token else None
    account.token_expires_at = tokens.expires_at


def _request_tokens(client: httpx2.Client, grant: dict[str, str]) -> Tokens:
    response = client.post(
        TOKEN_URL,
        headers={"Accept": "application/json"},
        data={
            "client_id": settings.github_client_id,
            "client_secret": settings.github_client_secret.get_secret_value(),
            **grant,
        },
    )
    response.raise_for_status()
    # GitHub reports a refused grant with status 200 and no access_token: a KeyError here.
    body = response.json()
    if not isinstance(body, dict):
        raise GithubError
    if body.get("error") == "bad_refresh_token":
        raise GithubAccessLostError
    expires_in = body.get("expires_in")
    return Tokens(
        access_token=body["access_token"],
        refresh_token=body.get("refresh_token"),
        expires_at=datetime.now(UTC) + timedelta(seconds=int(expires_in)) if expires_in else None,
    )


def _api_get(
    client: httpx2.Client,
    token: str,
    path: str,
    params: dict[str, str | int] | None = None,
    accept: str = "application/vnd.github+json",
) -> httpx2.Response:
    response = client.get(
        f"{API_URL}{path}",
        params=params,
        headers={"Accept": accept, "Authorization": f"Bearer {token}"},
    )
    if response.status_code in (httpx2.codes.FORBIDDEN, httpx2.codes.TOO_MANY_REQUESTS) and (
        "retry-after" in response.headers
        or response.headers.get("x-ratelimit-remaining") == "0"
        or "rate limit" in response.text.lower()
    ):
        raise GithubRateLimitError(_allowed_again_at(response))
    if response.status_code == httpx2.codes.UNAUTHORIZED:
        raise GithubAccessLostError
    return response

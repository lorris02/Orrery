import logging
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime, timedelta
from typing import Any, Literal, NamedTuple

import httpx2
from sqlalchemy import delete, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session, defer

from app.models import (
    CurrentFollower,
    FollowerCount,
    FollowerEvent,
    GithubAccount,
    Repo,
    RepoEvent,
    ScheduledWork,
)
from app.services import github
from app.services.alerts import send_alerts

logger = logging.getLogger(__name__)

FollowerTracking = Literal["hourly", "daily", "count"]
HOURLY_UP_TO = 5_000
DAILY_UP_TO = 50_000
DAILY_GAP = timedelta(hours=23)
ASK_ABOUT_AT_MOST = 20
READMES_A_CHECK = 50


class KnownFollower(NamedTuple):
    follower_login: str
    follower_github_id: int | None
    first_seen: datetime
    missing_since: datetime | None


Known = Sequence[KnownFollower]


def follower_tracking(followers: int) -> FollowerTracking:
    if followers <= HOURLY_UP_TO:
        return "hourly"
    return "daily" if followers <= DAILY_UP_TO else "count"


def last_follower_count(db: Session, account_id: int) -> int | None:
    return db.scalar(
        select(FollowerCount.count)
        .where(FollowerCount.github_account_id == account_id)
        .order_by(FollowerCount.date.desc())
        .limit(1)
    )


def check_account(
    db: Session, account_id: int, started_by_user: bool = False, after_install: bool = False
) -> bool:
    """Returns True when an install of the GitHub App made the traffic due at once."""
    account = db.get(GithubAccount, account_id)
    if account is None:
        return False
    token = github.get_access_token(db, account)
    # A user who is waiting may use the allowance that hourly checks leave untouched.
    reserve = 0 if started_by_user else github.CHECK_RESERVE
    started = datetime.now(UTC)

    with github.new_client() as client:
        # Everything is read before anything is saved, so a failed request can't look like
        # a wave of unfollows.
        profile = github.get_profile(client, token)
        tracking = follower_tracking(profile.followers)
        followers = None
        asked: dict[str, bool] = {}
        if _names_are_due(account, tracking):
            followers = github.list_followers(client, token, profile.username, reserve)
            missing = _find_missing(_known_followers(db, account), followers)
            asked = _ask_who_follows(client, token, profile.username, missing, followers)
        found = github.list_public_repos(client, token, profile.username, reserve)
        installation = github.find_installation(client, token, account.github_user_id)

        # The lock keeps an import running at the same time from recording the same change twice.
        db.refresh(account, with_for_update=True)
        if account.checked_at and account.checked_at > started:
            # A check that began later has already saved newer numbers.
            db.rollback()
            return False
        github.save_profile(account, profile, started)
        account.access_lost_at = None
        if followers is not None:
            _save_followers(db, account, followers, asked)
        elif tracking == "count":
            _save_total(db, account, profile.followers)
        _save_count(db, account, profile.followers)
        save_repos(db, account, found)
        newly_installed = installation not in (None, account.installation_id)
        account.installation_id = installation
        traffic_is_due = newly_installed or (after_install and installation is not None)
        if traffic_is_due:
            _start_traffic(db, account)
        if newly_installed:
            account.traffic_read_at = None
        send_alerts(db, account)
        db.commit()
        # The READMEs come last, so the numbers show up quickly.
        repos = (
            _saved_repos(db, account, found) if started_by_user else _without_readme(db, account)
        )
        save_readmes(db, client, token, profile.username, repos)
    return traffic_is_due


def _start_traffic(db: Session, account: GithubAccount) -> None:
    # Without the app these repos were skipped, which also counts as read for that day.
    db.execute(
        update(Repo).where(Repo.github_account_id == account.id).values(traffic_saved_on=None)
    )
    db.execute(
        update(ScheduledWork)
        .where(ScheduledWork.github_account_id == account.id, ScheduledWork.kind == "traffic")
        .values(due_at=datetime.now(UTC), failures=0)
    )


def _names_are_due(account: GithubAccount, tracking: FollowerTracking) -> bool:
    if tracking == "daily":
        last = account.followers_read_at
        return last is None or last <= datetime.now(UTC) - DAILY_GAP
    return tracking == "hourly"


def _known_followers(db: Session, account: GithubAccount) -> Known:
    rows = db.execute(
        select(
            CurrentFollower.follower_login,
            CurrentFollower.follower_github_id,
            CurrentFollower.first_seen,
            CurrentFollower.missing_since,
        ).where(CurrentFollower.github_account_id == account.id)
    )
    return [KnownFollower(*row) for row in rows]


def _find_missing(known: Known, followers: Mapping[int, str]) -> list[str]:
    logins = set(followers.values())
    return [
        row.follower_login
        for row in known
        if row.follower_github_id not in followers
        and (row.follower_github_id is not None or row.follower_login not in logins)
    ]


def _ask_who_follows(
    client: httpx2.Client,
    token: str,
    username: str,
    missing: Sequence[str],
    followers: Mapping[int, str],
) -> dict[str, bool]:
    # The list comes in pages, and someone can slip between two of them while it is read.
    if len(missing) > ASK_ABOUT_AT_MOST:
        return {}
    taken = set(followers.values())
    return {
        login: github.still_follows(client, token, login, username)
        for login in missing
        # GitHub would answer for the person who has the name now.
        if login not in taken
    }


def _save_followers(
    db: Session, account: GithubAccount, followers: Mapping[int, str], asked: Mapping[str, bool]
) -> None:
    now = datetime.now(UTC)
    first_read = account.followers_read_at is None
    account.followers_read_at = now
    known = _known_followers(db, account)
    missing = set(_find_missing(known, followers))
    by_id = {row.follower_github_id: row for row in known if row.follower_github_id is not None}
    by_login = {row.follower_login: row for row in known if row.follower_github_id is None}

    added: dict[int, str] = {}
    new_rows: list[dict[str, Any]] = []
    old_logins: set[str] = set()
    for github_id, login in followers.items():
        row = by_id.get(github_id) or by_login.get(login)
        if row is None:
            added[github_id] = login
        elif (row.follower_github_id, row.follower_login, row.missing_since) == (
            github_id,
            login,
            None,
        ):
            continue
        else:
            old_logins.add(row.follower_login)
        new_rows.append(
            {
                "github_account_id": account.id,
                "follower_login": login,
                "follower_github_id": github_id,
                "first_seen": row.first_seen if row else now,
            }
        )

    taken = set(followers.values())

    def is_gone(row: KnownFollower) -> bool:
        if row.follower_login in taken:
            return True
        # When too many are missing to ask about each, the next check decides.
        still_follows = asked.get(row.follower_login)
        return row.missing_since is not None if still_follows is None else not still_follows

    removed = {
        row.follower_login: row.follower_github_id
        for row in known
        if row.follower_login in missing and is_gone(row)
    }
    if confirmed := [login for login, follows in asked.items() if follows]:
        db.execute(
            update(CurrentFollower)
            .where(
                CurrentFollower.github_account_id == account.id,
                CurrentFollower.follower_login.in_(confirmed),
            )
            .values(missing_since=None)
        )
    if len(missing) > ASK_ABOUT_AT_MOST:
        unsure = missing - set(removed)
        db.execute(
            update(CurrentFollower)
            .where(
                CurrentFollower.github_account_id == account.id,
                CurrentFollower.follower_login.in_(unsure),
            )
            .values(missing_since=now)
        )
    # Deleted before the new rows go in, because a name can pass from one person to another.
    if gone := old_logins | set(removed):
        db.execute(
            delete(CurrentFollower).where(
                CurrentFollower.github_account_id == account.id,
                CurrentFollower.follower_login.in_(gone),
            )
        )
    if new_rows:
        db.execute(insert(CurrentFollower), new_rows)
    # On the first check every follower is new to the app, but not to the user.
    if first_read:
        return

    people: list[tuple[str, str, int | None]] = [
        ("follow", login, github_id) for github_id, login in added.items()
    ]
    people += [("unfollow", login, github_id) for login, github_id in removed.items()]
    for kind, login, person_id in sorted(people, key=lambda person: person[:2]):
        db.add(
            FollowerEvent(
                github_account_id=account.id,
                type=kind,
                actor_login=login,
                actor_github_id=person_id,
                detected_at=now,
            )
        )


def _save_total(db: Session, account: GithubAccount, followers: int) -> None:
    # The names would be out of date if the account ever goes back to being tracked by name.
    if account.followers_read_at is not None:
        account.followers_read_at = None
        db.execute(delete(CurrentFollower).where(CurrentFollower.github_account_id == account.id))
    before = last_follower_count(db, account.id)
    if before is None or before == followers:
        return
    db.add(
        FollowerEvent(
            github_account_id=account.id,
            type="follow" if followers > before else "unfollow",
            amount=abs(followers - before),
            detected_at=datetime.now(UTC),
        )
    )


def _save_count(db: Session, account: GithubAccount, followers: int) -> None:
    count = insert(FollowerCount).values(
        github_account_id=account.id, date=datetime.now(UTC).date(), count=followers
    )
    db.execute(
        count.on_conflict_do_update(
            index_elements=["github_account_id", "date"], set_={"count": count.excluded.count}
        )
    )


def save_repos(db: Session, account: GithubAccount, found: Sequence[github.PublicRepo]) -> None:
    now = datetime.now(UTC)
    saved = {repo.github_repo_id: repo for repo in _saved_repos(db, account, found)}
    for item in found:
        repo = saved.get(item.github_repo_id)
        if repo is None:
            repo = Repo(github_account_id=account.id, github_repo_id=item.github_repo_id)
            db.add(repo)
        else:
            for kind, amount in _count_changes(repo, item):
                db.add(RepoEvent(repo_id=repo.id, type=kind, amount=amount, happened_at=now))
        repo.name = item.name
        repo.description = item.description
        repo.language = item.language
        repo.stars = item.stars
        repo.forks = item.forks
        repo.pushed_at = item.pushed_at
        repo.synced_at = now
        repo.is_listed = True
    db.execute(
        update(Repo)
        .where(
            Repo.github_account_id == account.id,
            Repo.github_repo_id.not_in([item.github_repo_id for item in found]),
        )
        .values(is_listed=False)
    )


def _saved_repos(
    db: Session, account: GithubAccount, found: Sequence[github.PublicRepo]
) -> Sequence[Repo]:
    github_ids = [item.github_repo_id for item in found]
    # The READMEs are large, and the database host limits how much is read in a month.
    query = (
        select(Repo)
        .where(Repo.github_account_id == account.id, Repo.github_repo_id.in_(github_ids))
        .options(defer(Repo.readme_html))
    )
    return db.scalars(query.execution_options(populate_existing=True)).all()


def _without_readme(db: Session, account: GithubAccount) -> Sequence[Repo]:
    return db.scalars(
        select(Repo)
        .where(Repo.github_account_id == account.id, Repo.is_listed, Repo.readme_html.is_(None))
        .options(defer(Repo.readme_html))
        .order_by(Repo.id)
        .limit(READMES_A_CHECK)
    ).all()


def _count_changes(repo: Repo, item: github.PublicRepo) -> list[tuple[str, int]]:
    counts = [
        ("star", item.stars - repo.stars),
        ("unstar", repo.stars - item.stars),
        ("fork", item.forks - repo.forks),
    ]
    return [(kind, amount) for kind, amount in counts if amount > 0]


def save_readmes(
    db: Session, client: httpx2.Client, token: str, username: str, repos: Sequence[Repo]
) -> None:
    for repo in repos:
        try:
            # Empty means it has none. NULL means it wasn't read yet, so the next check does it.
            repo.readme_html = github.get_readme(client, token, username, repo.name) or ""
        except (github.GithubRateLimitError, github.GithubAccessLostError):
            logger.warning("READMEs of account %s wait for the next check", repo.github_account_id)
            return
        except github.GithubError:
            logger.warning("README of repo %s could not be read", repo.id)
        db.commit()

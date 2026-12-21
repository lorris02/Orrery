from collections.abc import Mapping, Sequence
from datetime import UTC, datetime, timedelta
from typing import Any, Literal

import httpx2
from sqlalchemy import Row, delete, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models import CurrentFollower, FollowerCount, FollowerEvent, GithubAccount
from app.services import github
from app.services.alerts import Change, send_alerts
from app.services.repos import save_readmes, save_repos

FollowerTracking = Literal["hourly", "daily", "count"]
HOURLY_UP_TO = 5_000
DAILY_UP_TO = 50_000
DAILY_GAP = timedelta(hours=23)
ASK_ABOUT_AT_MOST = 20

Known = Sequence[Row[Any]]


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


def check_account(db: Session, account_id: int) -> None:
    account = db.get(GithubAccount, account_id)
    if account is None:
        return
    token = github.get_access_token(db, account)

    with github.new_client() as client:
        # Everything is read before anything is saved, so a failed request can't look like
        # a wave of unfollows.
        profile = github.get_profile(client, token)
        tracking = follower_tracking(profile.followers)
        followers = None
        left: set[str] = set()
        if _names_are_due(account, tracking):
            followers = github.list_followers(client, token, profile.username)
            missing = _find_missing(_known_followers(db, account), followers)
            left = _confirm_left(client, token, profile.username, missing)
        found = github.list_public_repos(client, token, profile.username, github.CHECK_RESERVE)

        # The lock keeps an import running at the same time from recording the same change twice.
        db.refresh(account, with_for_update=True)
        account.username = profile.username
        changes: list[Change] = []
        if followers is not None:
            changes = _save_followers(db, account, followers, left)
        elif tracking == "count":
            _save_total(db, account, profile.followers)
        _save_count(db, account, profile.followers)
        new_repos, repo_changes = save_repos(db, account, found)
        send_alerts(db, account, changes + repo_changes)
        db.commit()
        save_readmes(db, client, token, profile.username, new_repos)


def _names_are_due(account: GithubAccount, tracking: FollowerTracking) -> bool:
    if tracking == "daily":
        last = account.followers_read_at
        return last is None or last <= datetime.now(UTC) - DAILY_GAP
    return tracking == "hourly"


def _known_followers(db: Session, account: GithubAccount) -> Known:
    return db.execute(
        select(
            CurrentFollower.follower_login,
            CurrentFollower.follower_github_id,
            CurrentFollower.first_seen,
            CurrentFollower.missing_since,
        ).where(CurrentFollower.github_account_id == account.id)
    ).all()


def _find_missing(known: Known, followers: Mapping[int, str]) -> list[str]:
    logins = set(followers.values())
    return [
        row.follower_login
        for row in known
        if row.follower_github_id not in followers
        and (row.follower_github_id is not None or row.follower_login not in logins)
    ]


def _confirm_left(
    client: httpx2.Client, token: str, username: str, missing: Sequence[str]
) -> set[str]:
    # The list comes in pages, and someone can slip between two of them while it is read.
    if len(missing) > ASK_ABOUT_AT_MOST:
        return set()
    return {login for login in missing if not github.still_follows(client, token, login, username)}


def _save_followers(
    db: Session, account: GithubAccount, followers: Mapping[int, str], left: set[str]
) -> list[Change]:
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

    # When too many are missing to ask about each, the next check decides.
    removed = {
        row.follower_login: row.follower_github_id
        for row in known
        if row.follower_login in missing and (row.follower_login in left or row.missing_since)
    }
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
        return []

    changes: list[Change] = []
    people = [("follow", login, github_id) for github_id, login in added.items()]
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
        changes.append({"type": kind, "login": login})
    return changes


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

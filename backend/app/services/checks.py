from datetime import UTC, datetime

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models import CurrentFollower, FollowerCount, FollowerEvent, GithubAccount
from app.services import github
from app.services.alerts import Change, send_alerts
from app.services.repos import save_readmes, save_repos


def check_account(db: Session, account_id: int) -> None:
    account = db.get(GithubAccount, account_id)
    if account is None:
        return
    token = github.get_access_token(db, account)

    with github.new_client() as client:
        # Everything is read before anything is saved, so a failed request can't look like
        # a wave of unfollows.
        username = github.get_username(client, token)
        followers = github.list_followers(client, token, username)
        found = github.list_public_repos(client, token, username, github.CHECK_RESERVE)

        # The lock keeps an import running at the same time from recording the same change twice.
        db.refresh(account, with_for_update=True)
        account.username = username
        changes = _save_followers(db, account, followers)
        new_repos, star_changes = save_repos(db, account, found)
        send_alerts(db, account, changes + star_changes)
        db.commit()
        save_readmes(db, client, token, username, new_repos)


def _save_followers(db: Session, account: GithubAccount, followers: set[str]) -> list[Change]:
    now = datetime.now(UTC)
    known = set(
        db.scalars(
            select(CurrentFollower.follower_login).where(
                CurrentFollower.github_account_id == account.id
            )
        )
    )
    checked_before = db.scalar(
        select(func.count())
        .select_from(FollowerCount)
        .where(FollowerCount.github_account_id == account.id)
    )
    added, removed = followers - known, known - followers
    changes: list[Change] = []

    db.add_all(
        CurrentFollower(github_account_id=account.id, follower_login=login, first_seen=now)
        for login in added
    )
    if removed:
        db.execute(
            delete(CurrentFollower).where(
                CurrentFollower.github_account_id == account.id,
                CurrentFollower.follower_login.in_(removed),
            )
        )
    # On the first check every follower is new to the app, but not to the user.
    if checked_before:
        for kind, logins in (("follow", added), ("unfollow", removed)):
            db.add_all(
                FollowerEvent(
                    github_account_id=account.id, type=kind, actor_login=login, detected_at=now
                )
                for login in sorted(logins)
            )
            changes += [{"type": kind, "login": login} for login in sorted(logins)]

    count = insert(FollowerCount).values(
        github_account_id=account.id, date=now.date(), count=len(followers)
    )
    db.execute(
        count.on_conflict_do_update(
            index_elements=["github_account_id", "date"], set_={"count": count.excluded.count}
        )
    )
    return changes

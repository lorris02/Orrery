from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.config import settings as app_settings
from app.models import (
    FollowerEvent,
    GithubAccount,
    Notification,
    NotificationSettings,
    Repo,
    RepoEvent,
    User,
)

Change = dict[str, Any]

SETTING_BY_TYPE = {
    "follow": "new_followers",
    "unfollow": "lost_followers",
    "star": "new_stars",
    "unstar": "lost_stars",
    "fork": "new_forks",
}


def send_email(to: str, subject: str, body: str) -> None:
    # Imported here because app.jobs imports this module.
    from app.jobs import queue_email

    queue_email(to, subject, body)


def get_settings(db: Session, user_id: int) -> NotificationSettings:
    db.execute(insert(NotificationSettings).values(user_id=user_id).on_conflict_do_nothing())
    return db.scalars(
        select(NotificationSettings).where(NotificationSettings.user_id == user_id)
    ).one()


def update_settings(db: Session, user: User, changes: dict[str, bool | str]) -> None:
    # Taken before the settings are read, so a check can't run between the two modes.
    account = _lock_account(db, user.id)
    settings = get_settings(db, user.id)
    old_mode, new_mode = settings.in_app_mode, changes.get("in_app_mode", settings.in_app_mode)
    if old_mode == "daily" and new_mode == "instant":
        _add_summary(db, account, settings)
        settings.summary_from = None
    elif old_mode == "instant" and new_mode == "daily":
        settings.summary_from = datetime.now(UTC)
    for name, value in changes.items():
        setattr(settings, name, value)
    db.commit()


def send_alerts(db: Session, account: GithubAccount, changes: Sequence[Change]) -> None:
    settings = get_settings(db, account.user_id)
    wanted = _only_wanted(settings, changes)
    if settings.in_app_mode == "daily" or not wanted:
        return
    now = datetime.now(UTC)
    subject = _text(wanted[0]) if len(wanted) == 1 else f"{len(wanted)} changes on your GitHub"
    emailed_at = _email_changes(db, settings, subject, wanted)
    db.add_all(
        Notification(
            user_id=account.user_id,
            type=change["type"],
            data={key: value for key, value in change.items() if key != "type"},
            emailed_at=emailed_at,
            created_at=now,
        )
        for change in wanted
    )


def send_summary(db: Session, user_id: int) -> None:
    account = _lock_account(db, user_id)
    settings = get_settings(db, user_id)
    if settings.in_app_mode == "daily":
        _add_summary(db, account, settings)
    db.commit()


def _lock_account(db: Session, user_id: int) -> GithubAccount | None:
    return db.scalar(
        select(GithubAccount).where(GithubAccount.user_id == user_id).with_for_update()
    )


def _add_summary(
    db: Session, account: GithubAccount | None, settings: NotificationSettings
) -> None:
    since, now = settings.summary_from, datetime.now(UTC)
    settings.summary_from = now
    if account is None or since is None:
        return
    wanted = _only_wanted(settings, _changes_since(db, account, since))
    if not wanted:
        return
    emailed_at = _email_changes(db, settings, "Your daily GitHub summary", wanted)
    db.add(
        Notification(
            user_id=settings.user_id,
            type="summary",
            data={"changes": wanted},
            emailed_at=emailed_at,
            created_at=now,
        )
    )


def _changes_since(db: Session, account: GithubAccount, since: datetime) -> list[Change]:
    followers = db.execute(
        select(FollowerEvent.type, FollowerEvent.actor_login)
        .where(FollowerEvent.github_account_id == account.id, FollowerEvent.detected_at > since)
        .order_by(FollowerEvent.id)
    )
    repos = db.execute(
        select(RepoEvent.type, Repo.id, Repo.name, RepoEvent.amount)
        .join(Repo, Repo.id == RepoEvent.repo_id)
        .where(Repo.github_account_id == account.id, RepoEvent.happened_at > since)
        .order_by(RepoEvent.id)
    )
    return [{"type": kind, "login": login} for kind, login in followers] + [
        {"type": kind, "repo_id": repo_id, "repo": name, "amount": amount}
        for kind, repo_id, name, amount in repos
    ]


def _only_wanted(settings: NotificationSettings, changes: Sequence[Change]) -> list[Change]:
    return [
        change
        for change in changes
        if change["type"] in SETTING_BY_TYPE and getattr(settings, SETTING_BY_TYPE[change["type"]])
    ]


def _email_changes(
    db: Session, settings: NotificationSettings, subject: str, changes: Sequence[Change]
) -> datetime | None:
    if not settings.email_enabled:
        return None
    to = db.scalars(select(User.email).where(User.id == settings.user_id)).one()
    lines = "\n".join(f"- {_text(change)}" for change in changes)
    # Queued before the changes are saved, so if the queue is down the next try finds them again.
    send_email(
        to,
        subject,
        f"{lines}\n\nChange or turn off these alerts: {app_settings.frontend_url}/settings\n",
    )
    return datetime.now(UTC)


def _text(change: Change) -> str:
    if change["type"] == "follow":
        return f"{change['login']} followed you"
    if change["type"] == "unfollow":
        return f"{change['login']} unfollowed you"
    amount = change["amount"]
    if change["type"] == "fork":
        return f"{change['repo']} got {amount} new {'fork' if amount == 1 else 'forks'}"
    stars = "star" if amount == 1 else "stars"
    if change["type"] == "star":
        return f"{change['repo']} got {amount} new {stars}"
    return f"{change['repo']} lost {amount} {stars}"

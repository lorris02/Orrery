from collections.abc import Sequence
from datetime import UTC, datetime, time, timedelta

from sqlalchemy import Select, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.config import settings as app_settings
from app.models import Email, GithubAccount, Notification, NotificationSettings, User
from app.services import emails
from app.services.changes import Change, describe, load_history

SETTING_BY_TYPE = {
    "follow": "new_followers",
    "unfollow": "lost_followers",
    "star": "new_stars",
    "unstar": "lost_stars",
    "fork": "new_forks",
}
MAX_SHOWN_A_DAY = 20
MAX_EMAIL_LINES = 20
MAX_EMAILS_A_DAY = 4
# An unfollow is shown a day later, so the days before today can still change.
DAYS_UPDATED = 3


def get_settings(db: Session, user_id: int) -> NotificationSettings:
    db.execute(insert(NotificationSettings).values(user_id=user_id).on_conflict_do_nothing())
    return db.scalars(
        select(NotificationSettings).where(NotificationSettings.user_id == user_id)
    ).one()


def update_settings(db: Session, user: User, changes: dict[str, bool | str]) -> None:
    # Taken before the settings are read, so a check can't run between the two modes.
    account = _lock_account(db, user.id)
    settings = get_settings(db, user.id)
    now = datetime.now(UTC)
    if changes.get("in_app_mode", settings.in_app_mode) != settings.in_app_mode:
        if settings.in_app_mode == "daily" and account is not None:
            _add_summary(db, account, settings, now)
        settings.summary_from = now
    if changes.get("email_enabled") and not settings.email_enabled:
        settings.email_from = now
        settings.refused_address = None
    if changes.get("email_enabled") is False:
        emails.drop_waiting_kinds(db, user.id, "alert", "weekly")
    elif changes.keys() & set(SETTING_BY_TYPE.values()):
        _take_back_waiting(db, settings)
    for name, value in changes.items():
        setattr(settings, name, value)
    db.commit()


def _take_back_waiting(db: Session, settings: NotificationSettings) -> None:
    """The next email is written with the new choice and covers the same time."""
    waiting = db.scalars(_waiting_alerts(settings.user_id)).all()
    if not waiting:
        return
    starts = [email.covers_from for email in waiting]
    settings.email_from = None if None in starts else min(at for at in starts if at is not None)
    for email in waiting:
        db.delete(email)


def _waiting_alerts(user_id: int) -> Select[Email]:
    return (
        select(Email)
        .where(Email.user_id == user_id, Email.kind == "alert", Email.state == "waiting")
        .with_for_update(skip_locked=True)
    )


def send_alerts(db: Session, account: GithubAccount) -> None:
    # Everything is worked out from the saved events, so they have to be in the database.
    db.flush()
    settings = get_settings(db, account.user_id)
    now = datetime.now(UTC)
    if settings.in_app_mode == "instant":
        _update_notifications(db, account, settings, now)
    if settings.email_mode == "instant" and _emails_today(db, account.user_id, now) < (
        MAX_EMAILS_A_DAY
    ):
        _email_changes(db, account, settings, now)


def send_digest(db: Session, user_id: int, with_email: bool = True) -> None:
    account = _lock_account(db, user_id)
    if account is None:
        return
    settings = get_settings(db, user_id)
    now = datetime.now(UTC)
    if settings.in_app_mode == "daily":
        _add_summary(db, account, settings, now)
    if settings.email_mode == "daily" and with_email:
        _email_changes(db, account, settings, now)
    db.commit()


def take_changes_to_email(
    db: Session, account: GithubAccount, settings: NotificationSettings, now: datetime
) -> tuple[list[Change], datetime | None]:
    """The changes no email has reported yet, and when they start."""
    since = settings.email_from
    # An email that is still waiting is replaced, so the user gets one instead of two.
    waiting = db.scalars(_waiting_alerts(account.user_id)).all()
    starts = [email.covers_from for email in waiting]
    reported_at = db.scalars(
        select(Email.created_at).where(
            Email.user_id == account.user_id, Email.kind.in_(("alert", "weekly"))
        )
    ).all()
    changes = _changes_since(db, account, settings, since, now, reported_at)
    settings.email_from = now
    if not changes or not waiting:
        return changes, since
    since = None if None in starts else min(start for start in starts if start is not None)
    for email in waiting:
        db.delete(email)
    return _changes_since(db, account, settings, since, now, reported_at), since


def list_changes(changes: Sequence[Change]) -> str:
    lines = [f"- {describe(change)}" for change in changes[:MAX_EMAIL_LINES]]
    if len(changes) > MAX_EMAIL_LINES:
        hidden = len(changes) - MAX_EMAIL_LINES
        lines.append(f"- and {hidden} more: {app_settings.frontend_url}")
    return "\n".join(lines)


def _lock_account(db: Session, user_id: int) -> GithubAccount | None:
    return db.scalar(
        select(GithubAccount).where(GithubAccount.user_id == user_id).with_for_update()
    )


def _changes_since(
    db: Session,
    account: GithubAccount,
    settings: NotificationSettings,
    since: datetime | None,
    now: datetime,
    reported_at: Sequence[datetime] = (),
) -> list[Change]:
    since = since or datetime.min.replace(tzinfo=UTC) + timedelta(days=365)
    history = load_history(db, account.id, since)
    history.reported_at = reported_at
    changes = history.between(since, now)
    return [change for change in changes if _is_on(settings, change["type"])]


def _is_on(settings: NotificationSettings, kind: str) -> bool:
    return bool(getattr(settings, SETTING_BY_TYPE[kind]))


def _update_notifications(
    db: Session, account: GithubAccount, settings: NotificationSettings, now: datetime
) -> None:
    today = datetime.combine(now.date(), time(), UTC)
    first_day = today - timedelta(days=DAYS_UPDATED - 1)
    history = load_history(db, account.id, first_day)
    for number in range(DAYS_UPDATED):
        day = first_day + timedelta(days=number)
        # Changes before this moment were part of a daily summary.
        start = max(day, settings.summary_from) if settings.summary_from else day
        end = min(day + timedelta(days=1), now)
        if start < end:
            _save_day(db, settings, start, history.between(start, end), now)


def _save_day(
    db: Session,
    settings: NotificationSettings,
    start: datetime,
    changes: Sequence[Change],
    now: datetime,
) -> None:
    prefix = f"{start.isoformat()} "
    saved = {
        item.group_key: item
        for item in db.scalars(
            select(Notification).where(
                Notification.user_id == settings.user_id,
                Notification.group_key.startswith(prefix, autoescape=True),
            )
        )
    }
    wanted = [change for change in changes if _is_on(settings, change["type"])]
    shown = wanted[:MAX_SHOWN_A_DAY]
    if hidden := len(wanted) - len(shown):
        shown.append({"type": "more", "amount": hidden})

    for change in shown:
        key = f"{prefix}{change['type']} {change.get('repo_id', '')}"
        data = {name: value for name, value in change.items() if name != "type"}
        item = saved.pop(key, None)
        if item is None:
            db.add(
                Notification(
                    user_id=settings.user_id,
                    type=change["type"],
                    data=data,
                    group_key=key,
                    created_at=now,
                )
            )
        elif item.data != data:
            if data["amount"] > item.data["amount"]:
                item.read_at, item.created_at = None, now
            item.data = data
    # What is left was undone during the day. A type that was turned off keeps what it had.
    for item in saved.values():
        if item.type == "more" or _is_on(settings, item.type):
            db.delete(item)


def _add_summary(
    db: Session, account: GithubAccount, settings: NotificationSettings, now: datetime
) -> None:
    changes = _changes_since(db, account, settings, settings.summary_from, now)
    settings.summary_from = now
    if changes:
        db.add(
            Notification(
                user_id=settings.user_id,
                type="summary",
                data={"changes": changes},
                created_at=now,
            )
        )


def _emails_today(db: Session, user_id: int, now: datetime) -> int:
    midnight = datetime.combine(now.date(), time(), UTC)
    query = select(func.count()).where(
        Email.user_id == user_id, Email.kind == "alert", Email.created_at >= midnight
    )
    return db.scalar(query) or 0


def _email_changes(
    db: Session, account: GithubAccount, settings: NotificationSettings, now: datetime
) -> None:
    if not emails.can_mail(db, settings):
        return
    changes, since = take_changes_to_email(db, account, settings, now)
    if not changes:
        return
    if settings.email_mode == "daily":
        subject = "Your daily GitHub summary"
    elif len(changes) == 1:
        subject = describe(changes[0])
    else:
        subject = f"{len(changes)} changes on your GitHub"
    emails.add(
        db,
        account.user_id,
        "alert",
        subject,
        f"{list_changes(changes)}\n\n"
        f"Change or turn off these emails: {app_settings.frontend_url}/settings/alerts\n",
        since,
    )

from collections.abc import Sequence
from datetime import UTC, datetime

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.models import FollowerEvent, GithubAccount, Notification, User
from app.schemas import NotificationOut, SummaryData
from app.services.github import avatar_url


def list_notifications(db: Session, user: User, limit: int) -> tuple[Sequence[Notification], bool]:
    # One extra row shows whether there are more.
    found = db.scalars(
        select(Notification)
        .where(Notification.user_id == user.id)
        .order_by(Notification.created_at.desc(), Notification.id.desc())
        .limit(limit + 1)
    ).all()
    return found[:limit], len(found) > limit


def count_unread(db: Session, user: User) -> int:
    query = select(func.count()).where(
        Notification.user_id == user.id, Notification.read_at.is_(None)
    )
    return db.scalar(query) or 0


def mark_read(db: Session, user: User, notification_id: int, read: bool) -> Notification | None:
    notification = db.scalar(
        select(Notification).where(
            Notification.id == notification_id, Notification.user_id == user.id
        )
    )
    if notification and (notification.read_at is not None) != read:
        notification.read_at = datetime.now(UTC) if read else None
        db.commit()
    return notification


def mark_all_read(db: Session, user: User) -> tuple[datetime, int]:
    """The returned time is shared by everything marked here, so undo can find it again."""
    now = datetime.now(UTC)
    marked = db.scalars(
        update(Notification)
        .where(Notification.user_id == user.id, Notification.read_at.is_(None))
        .values(read_at=now)
        .returning(Notification.id)
    ).all()
    db.commit()
    return now, len(marked)


def undo_mark_all_read(db: Session, user: User, read_at: datetime) -> None:
    db.execute(
        update(Notification)
        .where(Notification.user_id == user.id, Notification.read_at == read_at)
        .values(read_at=None)
    )
    db.commit()


def with_avatars(db: Session, user: User, found: Sequence[Notification]) -> list[NotificationOut]:
    items = [NotificationOut.model_validate(item) for item in found]
    logins = [_logins(item) for item in items]
    # Notifications only hold names; the ids behind the pictures are in the follower events.
    people = select(FollowerEvent.actor_login, FollowerEvent.actor_github_id).join(
        GithubAccount, GithubAccount.id == FollowerEvent.github_account_id
    )
    rows = db.execute(
        people.where(
            GithubAccount.user_id == user.id,
            FollowerEvent.actor_login.in_({login for names in logins for login in names}),
            FollowerEvent.actor_github_id.is_not(None),
        ).order_by(FollowerEvent.id)
    )
    avatars = {login: avatar_url(person) for login, person in rows if person is not None}
    for item, names in zip(items, logins, strict=True):
        item.avatars = {login: avatars[login] for login in names if login in avatars}
    return items


def _logins(item: NotificationOut) -> list[str]:
    if isinstance(item.data, SummaryData):
        return [login for change in item.data.changes for login in change.logins]
    return item.data.logins

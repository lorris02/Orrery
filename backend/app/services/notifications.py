from collections.abc import Sequence
from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Notification, User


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


def mark_read(db: Session, user: User, notification_id: int) -> Notification | None:
    notification = db.scalar(
        select(Notification).where(
            Notification.id == notification_id, Notification.user_id == user.id
        )
    )
    if notification and notification.read_at is None:
        notification.read_at = datetime.now(UTC)
        db.commit()
    return notification

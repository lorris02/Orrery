from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from app.deps import CurrentUser, DbSession
from app.models import Notification
from app.schemas import NotificationListOut, NotificationOut
from app.services import notifications

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("")
def list_notifications(
    user: CurrentUser, db: DbSession, limit: Annotated[int, Query(ge=1, le=500)] = 20
) -> NotificationListOut:
    found, has_more = notifications.list_notifications(db, user, limit)
    return NotificationListOut(
        unread_count=notifications.count_unread(db, user),
        has_more=has_more,
        notifications=[NotificationOut.model_validate(item) for item in found],
    )


@router.patch("/{notification_id}", response_model=NotificationOut)
def mark_read(notification_id: int, user: CurrentUser, db: DbSession) -> Notification:
    notification = notifications.mark_read(db, user, notification_id)
    if notification is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Notification not found")
    return notification

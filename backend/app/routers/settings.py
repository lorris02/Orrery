from fastapi import APIRouter

from app.deps import CurrentUser, DbSession
from app.models import NotificationSettings
from app.schemas import NotificationSettingsOut, NotificationSettingsUpdate
from app.services import alerts

router = APIRouter(prefix="/settings", tags=["settings"])


@router.get("/notifications", response_model=NotificationSettingsOut)
def get_notification_settings(user: CurrentUser, db: DbSession) -> NotificationSettings:
    settings = alerts.get_settings(db, user.id)
    db.commit()
    return settings


@router.patch("/notifications", response_model=NotificationSettingsOut)
def update_notification_settings(
    body: NotificationSettingsUpdate, user: CurrentUser, db: DbSession
) -> NotificationSettings:
    alerts.update_settings(db, user, body.model_dump(exclude_none=True))
    return alerts.get_settings(db, user.id)

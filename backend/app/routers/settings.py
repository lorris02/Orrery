from fastapi import APIRouter
from sqlalchemy.orm import Session

from app.deps import CurrentUser, DbSession
from app.models import User
from app.schemas import (
    AppearanceOut,
    AppearanceUpdate,
    NotificationSettingsOut,
    NotificationSettingsUpdate,
)
from app.services import alerts, emails

router = APIRouter(prefix="/settings", tags=["settings"])


@router.get("/notifications")
def get_notification_settings(user: CurrentUser, db: DbSession) -> NotificationSettingsOut:
    answer = show_settings(db, user)
    db.commit()
    return answer


@router.patch("/notifications")
def update_notification_settings(
    body: NotificationSettingsUpdate, user: CurrentUser, db: DbSession
) -> NotificationSettingsOut:
    alerts.update_settings(db, user, body.model_dump(exclude_none=True))
    return show_settings(db, user)


def show_settings(db: Session, user: User) -> NotificationSettingsOut:
    saved = alerts.get_settings(db, user.id)
    return NotificationSettingsOut(
        new_followers=saved.new_followers,
        lost_followers=saved.lost_followers,
        new_stars=saved.new_stars,
        lost_stars=saved.lost_stars,
        new_forks=saved.new_forks,
        email_enabled=saved.email_enabled,
        email_refused=emails.is_refused(db, saved),
        email_mode=saved.email_mode,
        in_app_mode=saved.in_app_mode,
    )


@router.patch("/appearance", response_model=AppearanceOut)
def update_appearance(body: AppearanceUpdate, user: CurrentUser, db: DbSession) -> User:
    for name, value in body.model_dump(exclude_none=True).items():
        setattr(user, name, value)
    db.commit()
    return user

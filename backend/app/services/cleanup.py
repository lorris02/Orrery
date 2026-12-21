from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, or_
from sqlalchemy.orm import Session

from app.models import AuthToken, Email, LoginSession, Notification

NOTIFICATIONS_KEPT = timedelta(days=90)
EMAILS_KEPT = timedelta(days=30)
CODES_KEPT = timedelta(days=7)


def delete_old_rows(db: Session) -> None:
    now = datetime.now(UTC)
    old_code = now - CODES_KEPT
    db.execute(delete(Notification).where(Notification.created_at < now - NOTIFICATIONS_KEPT))
    db.execute(delete(Email).where(Email.state != "waiting", Email.created_at < now - EMAILS_KEPT))
    db.execute(
        delete(AuthToken).where(or_(AuthToken.used_at < old_code, AuthToken.expires_at < old_code))
    )
    db.execute(delete(LoginSession).where(LoginSession.expires_at < now))
    db.commit()

from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import Base
from app.models import AuthToken, Email, LoginSession, Notification, User
from app.services import work

MODELS: tuple[type[Base], ...] = (Notification, Email, AuthToken, LoginSession)


def count(db: Session, model: type[Base]) -> int:
    return db.scalar(select(func.count()).select_from(model)) or 0


def test_only_old_rows_are_deleted(
    client: TestClient, db: Session, job_session: None, logged_in: str
) -> None:
    user_id = db.scalars(select(User.id).where(User.email == logged_in)).one()
    before = {model: count(db, model) for model in MODELS}
    now = datetime.now(UTC)

    def ago(days: int) -> datetime:
        return now - timedelta(days=days)

    for days in (89, 91):
        db.add(Notification(user_id=user_id, type="star", data={}, created_at=ago(days)))
    for days, state in ((29, "sent"), (31, "sent"), (31, "failed"), (31, "waiting")):
        db.add(
            Email(
                user_id=user_id,
                kind="alert",
                subject="x",
                state=state,
                created_at=ago(days),
                next_try_at=now + timedelta(days=1),
            )
        )
    for expired, used in ((6, None), (8, None), (6, 8)):
        db.add(
            AuthToken(
                user_id=user_id,
                type="verify",
                token_hash="0" * 64,
                expires_at=ago(expired),
                used_at=ago(used) if used else None,
            )
        )
    db.add(LoginSession(id_hash="0" * 64, user_id=user_id, expires_at=ago(1)))
    db.commit()

    work.run_due()

    added = {model: count(db, model) - before[model] for model in MODELS}
    assert added == {Notification: 1, Email: 2, AuthToken: 1, LoginSession: 0}
    assert client.get("/auth/me").status_code == 200

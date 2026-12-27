from datetime import UTC, datetime

from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app.config import settings
from app.models import GithubAccount, Notification, User
from app.services import emails, github
from app.services.alerts import get_settings


class NothingToMoveError(Exception):
    pass


def find_offered(db: Session, user: User) -> GithubAccount:
    """The account this user just signed in to on GitHub, while another user still has it."""
    offer = github.get_offer(user)
    account = offer and _find_account(db, offer)
    if not account or github.get_account(db, user):
        raise NothingToMoveError
    return account


def move_account(db: Session, user: User) -> GithubAccount:
    offer = github.get_offer(user, take=True)
    # The lock waits for a check that is saving right now.
    account = offer and _find_account(db, offer, lock=True)
    if not offer or not account or github.get_account(db, user):
        raise NothingToMoveError

    old_user = db.get_one(User, account.user_id)
    _hand_over_alerts(db, old_user.id, user.id)
    emails.drop_waiting(db, old_user.id)
    emails.add(
        db,
        old_user.id,
        "notice",
        "Your GitHub was moved to another Orrery account",
        f"Someone signed in to GitHub as {account.username} and moved it to a different Orrery "
        "account. Its saved history moved too, so this account doesn't have it any more.\n\n"
        "If that was you, there's nothing to do.\n\n"
        "If it wasn't, someone else can get into your GitHub. Change your GitHub password first. "
        "Then connect GitHub in Orrery again, which lets you move everything back: "
        f"{settings.frontend_url}/settings/github\n",
        to_address=old_user.email,
    )
    account.user_id = user.id
    github.use_offer(account, offer)
    db.commit()
    return account


def _find_account(db: Session, offer: github.Offer, lock: bool = False) -> GithubAccount | None:
    query = select(GithubAccount).where(GithubAccount.github_user_id == offer.github_user_id)
    return db.scalar(query.with_for_update() if lock else query)


def _hand_over_alerts(db: Session, old_id: int, new_id: int) -> None:
    db.execute(delete(Notification).where(Notification.user_id == new_id))
    db.execute(update(Notification).where(Notification.user_id == old_id).values(user_id=new_id))
    old, new = get_settings(db, old_id), get_settings(db, new_id)
    now = datetime.now(UTC)
    # Without a starting point the new user would be told about the whole history.
    new.email_from = now
    starts_summaries = new.in_app_mode == "daily" and old.in_app_mode == "instant"
    new.summary_from = now if starts_summaries else old.summary_from

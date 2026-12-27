import logging
from collections.abc import Callable
from datetime import UTC, date, datetime, time, timedelta
from time import monotonic

from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.celery_app import HOURLY_MINUTE
from app.config import settings
from app.db import SessionLocal
from app.models import GithubAccount, ScheduledWork
from app.services import cleanup, emails
from app.services.alerts import get_settings, send_digest
from app.services.checks import check_account
from app.services.github import GithubAccessLostError, GithubRateLimitError
from app.services.traffic import save_account_traffic
from app.services.weekly import send_weekly_summary

logger = logging.getLogger(__name__)

RUN_SECONDS = 20
MAX_RETRIES = 3
# A 401 can be a short problem at GitHub. The tries after the quick ones are an hour apart.
LOST_AFTER_TRIES = 6
# If the server stops halfway, the work is tried again after this long.
LEASE = timedelta(minutes=15)
FIRST_CHECK_AFTER = timedelta(minutes=2)
# A run waits for work that is due this soon. The rest is left for the next hourly start.
WAIT = timedelta(minutes=15)

# Each handler returns False when it ran out of time and has more to do.
Handler = Callable[[Session, int, datetime, float], bool]


def _check(db: Session, account_id: int, due_at: datetime, stop_at: float) -> bool:
    check_account(db, account_id)
    return True


def _traffic(db: Session, account_id: int, due_at: datetime, stop_at: float) -> bool:
    return save_account_traffic(db, account_id, datetime.now(UTC).date(), stop_at)


def _digest(db: Session, account_id: int, due_at: datetime, stop_at: float) -> bool:
    user_id = db.scalar(select(GithubAccount.user_id).where(GithubAccount.id == account_id))
    if user_id is not None:
        # On Mondays the changes are part of the weekly email.
        send_digest(db, user_id, with_email=due_at.weekday() != 0)
    return True


def _weekly(db: Session, account_id: int, due_at: datetime, stop_at: float) -> bool:
    # Counted from the day it was due, so a late run still covers the same week.
    monday = due_at.date() - timedelta(days=due_at.weekday())
    # Saved together with the next date, so a restart in between can't send it twice.
    send_weekly_summary(db, account_id, monday)
    return True


HANDLERS: dict[str, Handler] = {
    "check": _check,
    "traffic": _traffic,
    "digest": _digest,
    "weekly": _weekly,
}


def next_slot(kind: str, now: datetime) -> datetime:
    if kind == "check":
        # A little under an hour, so a late run doesn't push the next one past its turn.
        return now + timedelta(minutes=50)
    if kind == "traffic":
        return _next_time(now, time(2, 30, tzinfo=UTC))
    if kind == "digest":
        return _next_time(now, time(12, 10, tzinfo=UTC))
    return _next_time(now, time(12, 20, tzinfo=UTC), weekday=0)


def _next_time(now: datetime, at: time, weekday: int | None = None) -> datetime:
    day: date = now.date()
    while datetime.combine(day, at) <= now or weekday not in (None, day.weekday()):
        day += timedelta(days=1)
    return datetime.combine(day, at)


def schedule_account(db: Session, account_id: int) -> None:
    now = datetime.now(UTC)
    # The first check waits a moment for the repo import that starts at the same time.
    first = {"check": now + FIRST_CHECK_AFTER, "traffic": now + FIRST_CHECK_AFTER}
    rows = insert(ScheduledWork).values(
        [
            {
                "github_account_id": account_id,
                "kind": kind,
                "due_at": first.get(kind) or next_slot(kind, now),
            }
            for kind in HANDLERS
        ]
    )
    db.execute(
        rows.on_conflict_do_update(
            index_elements=["github_account_id", "kind"],
            set_={"due_at": rows.excluded.due_at, "failures": 0},
        )
    )


def next_run(db: Session, account: GithubAccount, kind: str) -> datetime | None:
    due_at = _due_at(db, account, kind)
    return None if due_at is None else expected_run(due_at, datetime.now(UTC))


def next_day(account: GithubAccount) -> datetime | None:
    """When the first number of the next day is saved. Days are counted in UTC."""
    if account.access_lost_at is not None:
        return None
    now = datetime.now(UTC)
    return expected_run(_next_time(now, time(tzinfo=UTC)), now)


def expected_run(due_at: datetime, now: datetime) -> datetime:
    earliest = max(due_at - WAIT, now)
    start = earliest.replace(minute=HOURLY_MINUTE, second=0, microsecond=0)
    if start < earliest:
        start += timedelta(hours=1)
    return max(start, due_at)


def first_fetch_is_running(db: Session, account: GithubAccount, followers: int | None) -> bool:
    if followers is None:
        kind = "check"
    elif account.installation_id is not None and account.traffic_read_at is None:
        kind = "traffic"
    else:
        return False
    due_at = _due_at(db, account, kind)
    # After too many failures the next try is hours away, and the page must not wait for it.
    return due_at is not None and abs(due_at - datetime.now(UTC)) <= LEASE


def _due_at(db: Session, account: GithubAccount, kind: str) -> datetime | None:
    if account.access_lost_at is not None:
        return None
    return db.scalar(
        select(ScheduledWork.due_at).where(
            ScheduledWork.github_account_id == account.id, ScheduledWork.kind == kind
        )
    )


def run_due() -> float | None:
    """Do what is due. Returns the seconds until more is due, or None if nothing is planned."""
    stop_at = monotonic() + RUN_SECONDS
    with SessionLocal() as db:
        cleanup.delete_old_rows(db)
        while monotonic() < stop_at:
            claimed = _claim(db)
            if claimed is None:
                break
            _run(db, *claimed, stop_at)
        due_at = db.scalar(
            select(func.min(ScheduledWork.due_at))
            .join(GithubAccount)
            .where(GithubAccount.access_lost_at.is_(None))
        )
        db.commit()
    return None if due_at is None else max(0.0, (due_at - datetime.now(UTC)).total_seconds())


def _claim(db: Session) -> tuple[int, str, datetime, int, datetime] | None:
    now = datetime.now(UTC)
    row = db.scalar(
        select(ScheduledWork)
        .join(GithubAccount)
        .where(ScheduledWork.due_at <= now, GithubAccount.access_lost_at.is_(None))
        .order_by(ScheduledWork.due_at)
        .limit(1)
        .with_for_update(skip_locked=True, of=ScheduledWork)
        .execution_options(populate_existing=True)
    )
    if row is None:
        return None
    leased_until = now + LEASE
    claimed = (row.github_account_id, row.kind, row.due_at, row.failures, leased_until)
    row.due_at = leased_until
    db.commit()
    return claimed


def _run(
    db: Session,
    account_id: int,
    kind: str,
    due_at: datetime,
    failures: int,
    leased_until: datetime,
    stop_at: float,
) -> None:
    retry_at: datetime | None = None
    lost = False
    try:
        finished = HANDLERS[kind](db, account_id, due_at, stop_at)
        failures = 0
        if not finished:
            retry_at = datetime.now(UTC)
    except GithubRateLimitError as error:
        db.rollback()
        logger.warning("%s postponed for account %s: GitHub allowance is low", kind, account_id)
        retry_at = error.retry_at
    except Exception as error:
        db.rollback()
        failures += 1
        logger.warning(
            "%s failed for account %s (try %s): %s",
            kind,
            account_id,
            failures,
            type(error).__name__,
        )
        if failures <= MAX_RETRIES:
            retry_at = datetime.now(UTC) + timedelta(seconds=10 * 2 ** (failures - 1))
        elif not isinstance(error, GithubAccessLostError):
            failures = 0
        elif failures < LOST_AFTER_TRIES:
            retry_at = next_slot("check", datetime.now(UTC))
        else:
            failures, lost = 0, True
    if lost:
        # The account first, in the same order as a check, so the two can't block each other.
        db.get(GithubAccount, account_id, with_for_update=True)
    # Someone else changed the time if the user installed the app, reconnected or disconnected
    # in the meantime. Their plan counts.
    planned = db.execute(
        update(ScheduledWork)
        .where(
            ScheduledWork.github_account_id == account_id,
            ScheduledWork.kind == kind,
            ScheduledWork.due_at == leased_until,
        )
        .values(due_at=retry_at or next_slot(kind, datetime.now(UTC)), failures=failures)
        .returning(ScheduledWork.kind)
        .execution_options(synchronize_session=False)
    ).first()
    if planned and lost:
        _stop_tracking(db, account_id)
    db.commit()


def _stop_tracking(db: Session, account_id: int) -> None:
    account = db.get(GithubAccount, account_id)
    if account is None:
        return
    account.access_lost_at = datetime.now(UTC)
    if emails.can_mail(db, get_settings(db, account.user_id)):
        emails.add(
            db,
            account.user_id,
            "notice",
            "Reconnect GitHub to keep tracking",
            "Orrery no longer has access to your GitHub account, so tracking has "
            "stopped. Your saved history is still there.\n\n"
            f"Reconnect GitHub: {settings.frontend_url}/settings/github\n",
        )

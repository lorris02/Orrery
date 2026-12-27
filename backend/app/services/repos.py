import json
import logging
from collections import Counter, defaultdict
from contextlib import suppress
from datetime import UTC, date, datetime, timedelta
from typing import Literal

from fastapi import BackgroundTasks
from kombu.exceptions import OperationalError
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, defer, joinedload

from app.db import SessionLocal
from app.jobs import queue_due_work
from app.models import GithubAccount, Repo, TrafficDaily, User
from app.ratelimit import allow_attempt
from app.redis_client import redis_client
from app.schemas import RepoListItem
from app.services import github
from app.services.changes import load_history
from app.services.checks import check_account
from app.services.errors import TooManyAttemptsError

logger = logging.getLogger(__name__)

ImportStatus = Literal["idle", "running", "failed"]
# A crashed import stops counting as running after this long.
RUNNING_SECONDS = 10 * 60
FAILED_SECONDS = 24 * 60 * 60
VIEW_DAYS = 30


class NotConnectedError(Exception):
    pass


class ImportRunningError(Exception):
    pass


STATUS_KEY = "repo_import"


def _status_key(user: User) -> str:
    return f"{STATUS_KEY}:{user.id}"


def get_import_status(user: User) -> ImportStatus:
    status = redis_client.get(_status_key(user))
    if status == "running":
        return "running"
    return "failed" if status == "failed" else "idle"


def get_import_changes(user: User) -> dict[str, int] | None:
    saved = redis_client.get(f"{_status_key(user)}:changes")
    return json.loads(str(saved)) if saved else None


def clear_import_status(user: User) -> None:
    redis_client.delete(_status_key(user), f"{_status_key(user)}:changes")


def request_import(
    db: Session, user: User, background: BackgroundTasks, after_install: bool = False
) -> None:
    account = github.get_account(db, user)
    if account is None:
        raise NotConnectedError
    if get_import_status(user) == "running":
        raise ImportRunningError
    if not allow_attempt(f"import:{user.email}"):
        raise TooManyAttemptsError
    if not start_import(user, account, background, after_install):
        raise ImportRunningError


def start_import(
    user: User, account: GithubAccount, background: BackgroundTasks, after_install: bool = False
) -> bool:
    key = _status_key(user)
    if redis_client.set(key, "running", ex=RUNNING_SECONDS, get=True) == "running":
        return False
    background.add_task(import_repos, account.id, key, after_install)
    return True


def import_repos(account_id: int, status_key: str, after_install: bool = False) -> None:
    succeeded = False
    traffic_is_due = False
    changes: dict[str, int] = {}
    started = datetime.now(UTC)
    try:
        with SessionLocal() as db:
            try:
                traffic_is_due = check_account(
                    db, account_id, started_by_user=True, after_install=after_install
                )
                changes = _count_changes_since(db, account_id, started)
            except SQLAlchemyError:
                # Saving fails this way when the user disconnects GitHub during an import.
                db.rollback()
                if db.scalar(select(GithubAccount.id).where(GithubAccount.id == account_id)):
                    raise
        succeeded = True
    except github.GithubError:
        logger.warning("Repo import failed for GitHub account %s", account_id)
    finally:
        if succeeded:
            redis_client.set(f"{status_key}:changes", json.dumps(changes), ex=RUNNING_SECONDS)
            redis_client.delete(status_key)
        else:
            redis_client.set(status_key, "failed", ex=FAILED_SECONDS)
    if traffic_is_due:
        with suppress(OperationalError):
            # If the queue is down, the next hourly start does it.
            queue_due_work()


def _count_changes_since(db: Session, account_id: int, since: datetime) -> dict[str, int]:
    changes: Counter[str] = Counter()
    for change in load_history(db, account_id, since).between(since, datetime.now(UTC)):
        changes[change["type"]] += change["amount"]
    return dict(changes)


def list_repos(db: Session, user: User) -> list[RepoListItem]:
    repos = db.scalars(
        select(Repo)
        .join(Repo.account)
        .where(GithubAccount.user_id == user.id)
        .options(defer(Repo.readme_html))
        .order_by(Repo.stars.desc(), Repo.name)
    ).all()
    today = datetime.now(UTC).date()
    days = [today - timedelta(days=age) for age in reversed(range(VIEW_DAYS))]
    views: dict[int, dict[date, int]] = defaultdict(dict)
    for repo_id, day, amount in db.execute(
        select(TrafficDaily.repo_id, TrafficDaily.date, TrafficDaily.views).where(
            TrafficDaily.repo_id.in_([repo.id for repo in repos]), TrafficDaily.date >= days[0]
        )
    ):
        views[repo_id][day] = amount
    items = []
    for repo in repos:
        item = RepoListItem.model_validate(repo)
        if saved := views.get(repo.id):
            item.daily_views = [saved.get(day) for day in days]
        items.append(item)
    return items


def get_repo(db: Session, user: User, repo_id: int) -> Repo | None:
    return db.scalar(
        select(Repo)
        .join(Repo.account)
        .where(Repo.id == repo_id, GithubAccount.user_id == user.id)
        .options(joinedload(Repo.account))
    )

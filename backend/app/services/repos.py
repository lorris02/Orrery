import logging
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from typing import Literal

import httpx2
from fastapi import BackgroundTasks
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, defer, joinedload

from app.db import SessionLocal
from app.models import GithubAccount, Repo, RepoEvent, TrafficDaily, User
from app.ratelimit import allow_attempt
from app.redis_client import redis_client
from app.schemas import RepoListItem
from app.services import github
from app.services.alerts import send_alerts
from app.services.errors import TooManyAttemptsError

logger = logging.getLogger(__name__)

ImportStatus = Literal["idle", "running", "failed"]
# A crashed import stops counting as running after this long.
RUNNING_SECONDS = 10 * 60
FAILED_SECONDS = 24 * 60 * 60
VIEW_DAYS = 90


class NotConnectedError(Exception):
    pass


class ImportRunningError(Exception):
    pass


def _status_key(user: User) -> str:
    return f"repo_import:{user.email}"


def get_import_status(user: User) -> ImportStatus:
    status = redis_client.get(_status_key(user))
    if status == "running":
        return "running"
    return "failed" if status == "failed" else "idle"


def clear_import_status(user: User) -> None:
    redis_client.delete(_status_key(user))


def request_import(db: Session, user: User, background: BackgroundTasks) -> None:
    account = github.get_account(db, user)
    if account is None:
        raise NotConnectedError
    if get_import_status(user) == "running":
        raise ImportRunningError
    if not allow_attempt(f"import:{user.email}"):
        raise TooManyAttemptsError
    if not start_import(user, account, background):
        raise ImportRunningError


def start_import(user: User, account: GithubAccount, background: BackgroundTasks) -> bool:
    key = _status_key(user)
    if redis_client.set(key, "running", ex=RUNNING_SECONDS, get=True) == "running":
        return False
    background.add_task(import_repos, account.id, key)
    return True


def import_repos(account_id: int, status_key: str) -> None:
    succeeded = False
    try:
        with SessionLocal() as db:
            try:
                _import_repos(db, account_id)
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
            redis_client.delete(status_key)
        else:
            redis_client.set(status_key, "failed", ex=FAILED_SECONDS)


def _import_repos(db: Session, account_id: int) -> None:
    account = db.get(GithubAccount, account_id)
    if account is None:
        return
    token = github.get_access_token(db, account)

    with github.new_client() as client:
        found = github.list_public_repos(client, token, account.username)
        db.refresh(account, with_for_update=True)
        save_repos(db, account, found)
        send_alerts(db, account)
        # Saved before the READMEs so the list shows up quickly.
        db.commit()

        github_ids = [item.github_repo_id for item in found]
        repos = db.scalars(select(Repo).where(Repo.github_repo_id.in_(github_ids))).all()
        save_readmes(db, client, token, account.username, repos)


def save_repos(
    db: Session, account: GithubAccount, found: Sequence[github.PublicRepo]
) -> list[Repo]:
    now = datetime.now(UTC)
    github_ids = [item.github_repo_id for item in found]
    query = select(Repo).where(Repo.github_repo_id.in_(github_ids))
    saved = {
        repo.github_repo_id: repo
        for repo in db.scalars(query.execution_options(populate_existing=True))
    }
    new_repos: list[Repo] = []
    for item in found:
        repo = saved.get(item.github_repo_id)
        if repo is None:
            repo = Repo(github_repo_id=item.github_repo_id)
            db.add(repo)
            new_repos.append(repo)
        else:
            for kind, amount in _count_changes(repo, item):
                db.add(RepoEvent(repo_id=repo.id, type=kind, amount=amount, happened_at=now))
        repo.github_account_id = account.id
        repo.name = item.name
        repo.description = item.description
        repo.language = item.language
        repo.stars = item.stars
        repo.forks = item.forks
        repo.synced_at = now
    return new_repos


def _count_changes(repo: Repo, item: github.PublicRepo) -> list[tuple[str, int]]:
    counts = [
        ("star", item.stars - repo.stars),
        ("unstar", repo.stars - item.stars),
        ("fork", item.forks - repo.forks),
    ]
    return [(kind, amount) for kind, amount in counts if amount > 0]


def save_readmes(
    db: Session, client: httpx2.Client, token: str, username: str, repos: Sequence[Repo]
) -> None:
    for repo in repos:
        repo.readme_html = github.get_readme(client, token, username, repo.name)
        db.commit()


def list_repos(db: Session, user: User) -> list[RepoListItem]:
    first = datetime.now(UTC).date() - timedelta(days=VIEW_DAYS - 1)
    views = (
        select(func.sum(TrafficDaily.views).filter(TrafficDaily.date >= first))
        .where(TrafficDaily.repo_id == Repo.id)
        .scalar_subquery()
    )
    query = (
        select(Repo, views)
        .join(Repo.account)
        .where(GithubAccount.user_id == user.id)
        .options(defer(Repo.readme_html))
        .order_by(Repo.stars.desc(), Repo.name)
    )
    return [
        RepoListItem.model_validate(repo).model_copy(update={"views": total})
        for repo, total in db.execute(query)
    ]


def get_repo(db: Session, user: User, repo_id: int) -> Repo | None:
    return db.scalar(
        select(Repo)
        .join(Repo.account)
        .where(Repo.id == repo_id, GithubAccount.user_id == user.id)
        .options(joinedload(Repo.account))
    )

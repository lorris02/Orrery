from datetime import UTC, date, datetime, timedelta
from typing import NamedTuple

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import FollowerEvent, GithubAccount, Repo, RepoEvent, TrafficDaily

GITHUB_DAYS = 14


class Saved(NamedTuple):
    username: str
    repos: int
    days: int
    days_only_here: int
    first_day: date | None
    changes: int


def count_saved(db: Session, account: GithubAccount) -> Saved:
    repos = select(Repo.id).where(Repo.github_account_id == account.id)
    # GitHub shows traffic for today and the 13 days before it.
    oldest_on_github = datetime.now(UTC).date() - timedelta(days=GITHUB_DAYS - 1)
    day = TrafficDaily.date
    days, days_only_here, first_day = (
        db.execute(
            select(
                func.count(day.distinct()),
                func.count(day.distinct()).filter(day < oldest_on_github),
                func.min(day),
            ).where(TrafficDaily.repo_id.in_(repos))
        )
        .one()
        ._tuple()
    )
    followers = db.scalar(
        select(func.sum(FollowerEvent.amount)).where(FollowerEvent.github_account_id == account.id)
    )
    stars = db.scalar(select(func.sum(RepoEvent.amount)).where(RepoEvent.repo_id.in_(repos)))
    return Saved(
        username=account.username,
        repos=db.scalar(select(func.count()).select_from(repos.subquery())) or 0,
        days=days,
        days_only_here=days_only_here,
        first_day=first_day,
        changes=(followers or 0) + (stars or 0),
    )

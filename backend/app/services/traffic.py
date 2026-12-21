import logging
from datetime import UTC, datetime

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models import GithubAccount, Repo, TrafficDaily, TrafficReferrer
from app.services import github

logger = logging.getLogger(__name__)

COUNTS = ("views", "unique_views", "clones", "unique_clones")


def save_account_traffic(db: Session, account_id: int) -> None:
    account = db.get(GithubAccount, account_id)
    if account is None:
        return
    token = github.get_access_token(db, account)
    query = select(Repo.id, Repo.name).where(Repo.github_account_id == account_id).order_by(Repo.id)
    repos = db.execute(query).all()

    with github.new_client() as client:
        for repo_id, name in repos:
            try:
                traffic = github.get_traffic(client, token, account.username, name)
            except github.GithubAccessError:
                logger.warning("No access to traffic for repo %s", repo_id)
                continue
            _save_traffic(db, repo_id, traffic)
            db.commit()


def _save_traffic(db: Session, repo_id: int, traffic: github.Traffic) -> None:
    if traffic.days:
        rows = insert(TrafficDaily).values(
            [
                {
                    "repo_id": repo_id,
                    "date": day,
                    "views": item.views,
                    "unique_views": item.unique_views,
                    "clones": item.clones,
                    "unique_clones": item.unique_clones,
                }
                for day, item in traffic.days.items()
            ]
        )
        # A day's numbers only grow, so a lower one means GitHub has started to drop that day.
        db.execute(
            rows.on_conflict_do_update(
                index_elements=["repo_id", "date"],
                set_={
                    name: func.greatest(getattr(TrafficDaily, name), rows.excluded[name])
                    for name in COUNTS
                },
            )
        )

    today = datetime.now(UTC).date()
    db.execute(
        delete(TrafficReferrer).where(
            TrafficReferrer.repo_id == repo_id, TrafficReferrer.date == today
        )
    )
    db.add_all(
        TrafficReferrer(
            repo_id=repo_id,
            date=today,
            referrer=item.referrer,
            count=item.count,
            uniques=item.uniques,
        )
        for item in traffic.referrers
    )

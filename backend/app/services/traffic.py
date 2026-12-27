import logging
from datetime import UTC, date, datetime, timedelta
from time import monotonic

from sqlalchemy import Integer, delete, func, or_, select, type_coerce, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session, aliased

from app.models import GithubAccount, Repo, TrafficDaily, TrafficReferrer
from app.services import github

logger = logging.getLogger(__name__)

# With this many errors one after another, GitHub itself is down.
OUTAGE_AFTER = 5
REFERRER_DAYS_KEPT = 90
GITHUB_DAYS = 14
COUNTS = ("views", "unique_views", "clones", "unique_clones")


def save_account_traffic(
    db: Session, account_id: int, only_missing_on: date | None = None, stop_at: float | None = None
) -> bool:
    """Returns False when time ran out and some repos are left."""
    account = db.get(GithubAccount, account_id)
    if account is None:
        return True
    token = github.get_access_token(db, account)
    # In random order, so repos that keep failing can't hold up the same others every time.
    query = (
        select(Repo.id, Repo.name)
        .where(Repo.github_account_id == account_id, Repo.is_listed)
        .order_by(func.random())
    )
    if only_missing_on:
        query = query.where(
            or_(Repo.traffic_saved_on.is_(None), Repo.traffic_saved_on < only_missing_on)
        )
    repos = db.execute(query).all()
    done = failed = failed_in_a_row = 0

    with github.new_client() as client:
        for repo_id, name in repos:
            if stop_at and monotonic() >= stop_at:
                if failed and not done:
                    raise github.GithubError
                return False
            try:
                traffic = github.get_traffic(client, token, account.username, name)
            except github.GithubAccessError:
                logger.warning("No access to traffic for repo %s", repo_id)
            except (github.GithubRateLimitError, github.GithubAccessLostError):
                raise
            except github.GithubError:
                logger.warning("Traffic of repo %s could not be read", repo_id)
                failed += 1
                failed_in_a_row += 1
                if failed_in_a_row == OUTAGE_AFTER:
                    raise
                continue
            else:
                _save_traffic(db, repo_id, traffic)
            db.execute(
                update(Repo)
                .where(Repo.id == repo_id)
                .values(traffic_saved_on=datetime.now(UTC).date())
            )
            db.commit()
            done += 1
            failed_in_a_row = 0
    db.execute(
        update(GithubAccount)
        .where(GithubAccount.id == account_id)
        .values(traffic_read_at=datetime.now(UTC))
    )
    db.commit()
    if failed:
        # The next try only reads the repos that are still missing.
        raise github.GithubError
    return True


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
    _thin_out_referrers(db, repo_id, today)


def _thin_out_referrers(db: Session, repo_id: int, today: date) -> None:
    """Of old days, keep the newest in every 14, because each one covers the 14 before it."""
    newer = aliased(TrafficReferrer)
    start = date(2000, 1, 3)
    # Whole numbers, so all days of a block get the same one.
    block = type_coerce(TrafficReferrer.date - start, Integer) // GITHUB_DAYS
    newer_block = type_coerce(newer.date - start, Integer) // GITHUB_DAYS
    db.execute(
        delete(TrafficReferrer).where(
            TrafficReferrer.repo_id == repo_id,
            TrafficReferrer.date < today - timedelta(days=REFERRER_DAYS_KEPT),
            select(newer.date)
            .where(
                newer.repo_id == repo_id,
                newer.date > TrafficReferrer.date,
                newer_block == block,
            )
            .exists(),
        )
    )

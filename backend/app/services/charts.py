from collections.abc import Sequence
from datetime import UTC, date, datetime, time, timedelta

from sqlalchemy import case, func, or_, select
from sqlalchemy.orm import Session

from app.models import (
    FollowerCount,
    FollowerEvent,
    GithubAccount,
    Repo,
    RepoEvent,
    TrafficDaily,
    TrafficReferrer,
    User,
)
from app.schemas import DashboardOut, DashboardTraffic, DayCount, RepoTraffic

CHANGE_DAYS = 7
TRAFFIC_DAYS = 14
CHART_DAYS = 90


def star_history(db: Session, repo: Repo) -> list[DayCount]:
    signed = case((RepoEvent.type == "star", RepoEvent.amount), else_=-RepoEvent.amount)
    day = func.date(func.timezone("UTC", RepoEvent.happened_at))
    rows = db.execute(
        select(day, func.sum(signed))
        .where(RepoEvent.repo_id == repo.id, RepoEvent.type.in_(("star", "unstar")))
        .group_by(day)
    )
    changes = {changed_on: total for changed_on, total in rows}

    # Only today's total is stored, so earlier days are worked out backwards from it.
    history = []
    current, count = _today(), repo.stars
    first = repo.added_at.astimezone(UTC).date()
    while current >= first:
        history.append(DayCount(date=current, count=count))
        count -= changes.get(current, 0)
        current -= timedelta(days=1)
    return history[::-1]


def follower_history(db: Session, user: User) -> Sequence[FollowerCount]:
    return db.scalars(
        select(FollowerCount)
        .join(GithubAccount, GithubAccount.id == FollowerCount.github_account_id)
        .where(GithubAccount.user_id == user.id)
        .order_by(FollowerCount.date)
    ).all()


def traffic_history(
    db: Session, repo: Repo, first: date | None, last: date | None
) -> tuple[Sequence[TrafficDaily], Sequence[TrafficReferrer]]:
    days = select(TrafficDaily).where(TrafficDaily.repo_id == repo.id)
    newest = select(func.max(TrafficReferrer.date)).where(TrafficReferrer.repo_id == repo.id)
    if first:
        days = days.where(TrafficDaily.date >= first)
        newest = newest.where(TrafficReferrer.date >= first)
    if last:
        days = days.where(TrafficDaily.date <= last)
        newest = newest.where(TrafficReferrer.date <= last)
    saved = db.scalars(days.order_by(TrafficDaily.date)).all()
    # Each saved day of referrers already covers GitHub's last 14 days, so only one is shown.
    # An older one says nothing about the newest days: GitHub had no referrers for them.
    if saved:
        newest = newest.where(TrafficReferrer.date > saved[-1].date - timedelta(days=TRAFFIC_DAYS))
    referrers = (
        select(TrafficReferrer)
        .where(TrafficReferrer.repo_id == repo.id, TrafficReferrer.date == newest.scalar_subquery())
        .order_by(TrafficReferrer.count.desc(), TrafficReferrer.referrer)
    )
    return saved, db.scalars(referrers).all()


def dashboard(db: Session, user: User) -> DashboardOut:
    account = db.scalar(select(GithubAccount).where(GithubAccount.user_id == user.id))
    if account is None:
        return DashboardOut(connected=False)
    account_id = account.id
    today = _today()
    since = datetime.combine(today - timedelta(days=CHANGE_DAYS - 1), time(), UTC)

    repos, stars, forks, updated_at = db.execute(
        select(
            func.count(),
            func.coalesce(func.sum(Repo.stars), 0),
            func.coalesce(func.sum(Repo.forks), 0),
            func.max(Repo.synced_at),
        ).where(Repo.github_account_id == account_id)
    ).one()
    followers = db.scalar(
        select(FollowerCount.count)
        .where(FollowerCount.github_account_id == account_id)
        .order_by(FollowerCount.date.desc())
        .limit(1)
    )
    followers_change = db.scalar(
        select(
            func.coalesce(
                func.sum(
                    case(
                        (FollowerEvent.type == "follow", FollowerEvent.amount),
                        else_=-FollowerEvent.amount,
                    )
                ),
                0,
            )
        ).where(FollowerEvent.github_account_id == account_id, FollowerEvent.detected_at >= since)
    )
    signed = case((RepoEvent.type == "star", RepoEvent.amount), else_=-RepoEvent.amount)
    stars_change = db.scalar(
        select(func.coalesce(func.sum(signed), 0))
        .join(Repo, Repo.id == RepoEvent.repo_id)
        .where(
            Repo.github_account_id == account_id,
            RepoEvent.type.in_(("star", "unstar")),
            RepoEvent.happened_at >= since,
        )
    )
    rows = db.execute(
        select(TrafficDaily.date, func.sum(TrafficDaily.views), func.sum(TrafficDaily.clones))
        .join(Repo, Repo.id == TrafficDaily.repo_id)
        .where(
            Repo.github_account_id == account_id,
            TrafficDaily.date > today - timedelta(days=CHART_DAYS),
        )
        .group_by(TrafficDaily.date)
        .order_by(TrafficDaily.date)
    )
    traffic = [
        DashboardTraffic(date=day, views=views, clones=clones) for day, views, clones in rows
    ]
    recent = [day for day in traffic if day.date > today - timedelta(days=TRAFFIC_DAYS)]
    return DashboardOut(
        connected=True,
        needs_reconnect=account.access_lost_at is not None,
        followers=followers,
        followers_change=followers_change or 0,
        repos=repos,
        stars=stars,
        stars_change=stars_change or 0,
        forks=forks,
        views=sum(day.views for day in recent),
        clones=sum(day.clones for day in recent),
        updated_at=updated_at,
        traffic=traffic,
    )


def day_traffic(db: Session, user: User, day: date) -> list[RepoTraffic]:
    rows = db.execute(
        select(Repo.id, Repo.name, TrafficDaily.views, TrafficDaily.clones)
        .join(TrafficDaily, TrafficDaily.repo_id == Repo.id)
        .join(GithubAccount, GithubAccount.id == Repo.github_account_id)
        .where(
            GithubAccount.user_id == user.id,
            TrafficDaily.date == day,
            or_(TrafficDaily.views > 0, TrafficDaily.clones > 0),
        )
        .order_by(TrafficDaily.views.desc(), TrafficDaily.clones.desc(), Repo.name)
    )
    return [RepoTraffic.model_validate(row) for row in rows]


def _today() -> date:
    return datetime.now(UTC).date()

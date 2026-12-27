from datetime import UTC, date, datetime, time, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import settings as app_settings
from app.models import FollowerEvent, GithubAccount, Repo, RepoEvent, TrafficDaily
from app.services import alerts, emails


def send_weekly_summary(db: Session, account_id: int, today: date) -> None:
    account = db.get(GithubAccount, account_id)
    if account is None:
        return
    db.refresh(account, with_for_update=True)
    settings = alerts.get_settings(db, account.user_id)
    if not emails.can_mail(db, settings):
        return
    # The last 7 full days: today is left out because it isn't over.
    first = today - timedelta(days=7)
    start, end = (datetime.combine(day, time(), UTC) for day in (first, today))

    followers = {
        kind: total
        for kind, total in db.execute(
            select(FollowerEvent.type, func.sum(FollowerEvent.amount))
            .where(
                FollowerEvent.github_account_id == account_id,
                FollowerEvent.detected_at >= start,
                FollowerEvent.detected_at < end,
            )
            .group_by(FollowerEvent.type)
        )
    }
    repo_events = {
        kind: total
        for kind, total in db.execute(
            select(RepoEvent.type, func.sum(RepoEvent.amount))
            .join(Repo, Repo.id == RepoEvent.repo_id)
            .where(
                Repo.github_account_id == account_id,
                RepoEvent.happened_at >= start,
                RepoEvent.happened_at < end,
            )
            .group_by(RepoEvent.type)
        )
    }
    views, clones = db.execute(
        select(
            func.coalesce(func.sum(TrafficDaily.views), 0),
            func.coalesce(func.sum(TrafficDaily.clones), 0),
        )
        .join(Repo, Repo.id == TrafficDaily.repo_id)
        .where(
            Repo.github_account_id == account_id,
            TrafficDaily.date >= first,
            TrafficDaily.date < today,
        )
    ).one()

    if account.installation_id is None and not views and not clones:
        traffic = f"not tracked. Install Orrery on your repos: {app_settings.frontend_url}/"
    else:
        traffic = f"{_count(views, 'view')}, {_count(clones, 'clone')}"

    last = today - timedelta(days=1)
    changes, _ = alerts.take_changes_to_email(db, account, settings, datetime.now(UTC))
    latest = f"Since your last email:\n{alerts.list_changes(changes)}\n\n" if changes else ""
    emails.add(
        db,
        account.user_id,
        "weekly",
        "Your weekly GitHub summary",
        f"{first:%b} {first.day} to {last:%b} {last.day}, {last.year}\n\n"
        f"Followers: {followers.get('follow', 0)} new, {followers.get('unfollow', 0)} lost\n"
        f"Stars: {repo_events.get('star', 0)} new, {repo_events.get('unstar', 0)} lost\n"
        f"Forks: {repo_events.get('fork', 0)} new\n"
        f"Traffic: {traffic}\n\n"
        f"{latest}"
        f"Turn off emails: {app_settings.frontend_url}/settings/alerts\n",
    )


def _count(amount: int, thing: str) -> str:
    return f"{amount} {thing}" if amount == 1 else f"{amount} {thing}s"

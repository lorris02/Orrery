from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, date, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import jobs
from app.celery_app import celery_app
from app.models import FollowerEvent, GithubAccount, Repo, RepoEvent, TrafficDaily, User
from app.services.weekly import send_weekly_summary
from tests.fake_github import FakeGithub, connect
from tests.helpers import Outbox

MONDAY = date(2026, 12, 21)


@pytest.fixture
def account(
    client: TestClient, db: Session, github: FakeGithub, outbox: Outbox, logged_in: str
) -> GithubAccount:
    connect(client)
    outbox.clear()
    return db.scalars(select(GithubAccount)).one()


def at(day: int) -> datetime:
    return datetime(2026, 12, day, 9, tzinfo=UTC)


def add_history(db: Session, account: GithubAccount) -> None:
    small, popular = db.scalars(select(Repo).order_by(Repo.github_repo_id)).all()
    inside_and_outside = [("follow", 14), ("follow", 20), ("unfollow", 16), ("follow", 13)]
    db.add_all(
        FollowerEvent(
            github_account_id=account.id, type=kind, actor_login=f"user-{day}", detected_at=at(day)
        )
        for kind, day in [*inside_and_outside, ("unfollow", 21)]
    )
    db.add_all(
        RepoEvent(repo_id=repo.id, type=kind, amount=amount, happened_at=at(day))
        for repo, kind, amount, day in [
            (small, "star", 3, 15),
            (popular, "star", 2, 20),
            (popular, "unstar", 4, 18),
            (popular, "star", 50, 13),
            (small, "fork", 2, 16),
            (popular, "fork", 9, 21),
        ]
    )
    db.add_all(
        TrafficDaily(
            repo_id=repo.id,
            date=date(2026, 12, day),
            views=views,
            unique_views=1,
            clones=clones,
            unique_clones=1,
        )
        for repo, day, views, clones in [
            (small, 14, 10, 1),
            (popular, 20, 7, 2),
            (popular, 13, 500, 500),
            (popular, 21, 500, 500),
        ]
    )
    db.commit()


def test_weekly_email_has_followers_stars_and_traffic(
    db: Session, outbox: Outbox, account: GithubAccount, logged_in: str
) -> None:
    add_history(db, account)
    send_weekly_summary(db, account.id, MONDAY)

    [(to, subject, body)] = outbox
    assert to == logged_in
    assert "weekly" in subject.lower()
    assert "14 Dec 2026 to 20 Dec 2026" in body
    assert "Followers: 2 new, 1 lost" in body
    assert "Stars: 5 new, 4 lost" in body
    assert "Forks: 2 new" in body
    assert "Traffic: 17 views, 3 clones" in body
    assert "/settings" in body


def test_quiet_week_still_sends_an_email(
    db: Session, outbox: Outbox, account: GithubAccount
) -> None:
    send_weekly_summary(db, account.id, MONDAY)

    assert "Followers: 0 new, 0 lost" in outbox[0][2]
    assert "Traffic: 0 views, 0 clones" in outbox[0][2]


def test_no_weekly_email_when_email_is_off(
    client: TestClient, db: Session, outbox: Outbox, account: GithubAccount
) -> None:
    client.patch("/settings/notifications", json={"email_enabled": False})
    send_weekly_summary(db, account.id, MONDAY)

    assert outbox == []


def test_disconnected_account_is_skipped(db: Session, outbox: Outbox) -> None:
    send_weekly_summary(db, 0, MONDAY)

    assert outbox == []


def test_other_accounts_are_not_counted(
    db: Session, outbox: Outbox, account: GithubAccount
) -> None:
    add_history(db, account)
    other = User(email="other@example.com", password_hash="fake-hash")
    db.add(other)
    db.flush()
    other_account = GithubAccount(
        user_id=other.id, github_user_id=77, username="other", access_token="fake-encrypted"
    )
    db.add(other_account)
    db.commit()
    send_weekly_summary(db, other_account.id, MONDAY)

    [(to, _, body)] = outbox
    assert to == "other@example.com"
    assert "Followers: 0 new, 0 lost" in body
    assert "Stars: 0 new, 0 lost" in body


def test_weekly_job_queues_every_account(
    db: Session, outbox: Outbox, account: GithubAccount, monkeypatch: pytest.MonkeyPatch
) -> None:
    @contextmanager
    def test_session() -> Iterator[Session]:
        yield db

    monkeypatch.setattr("app.jobs.SessionLocal", test_session)
    queued: list[tuple[int, str]] = []
    monkeypatch.setattr(jobs.send_weekly_job, "delay", lambda *args: queued.append(args))
    jobs.send_all_weekly.apply()

    assert queued == [(account.id, datetime.now(UTC).date().isoformat())]
    assert not jobs.send_weekly_job.apply(args=(account.id, "2026-12-21")).failed()
    assert "14 Dec 2026" in outbox[0][2]


def test_weekly_email_is_scheduled_once_a_week() -> None:
    entry = celery_app.conf.beat_schedule["weekly-summaries"]

    assert entry["task"] == jobs.send_all_weekly.name
    assert entry["schedule"].day_of_week == {1}
    assert (len(entry["schedule"].hour), len(entry["schedule"].minute)) == (1, 1)

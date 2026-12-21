from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, date, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import jobs
from app.celery_app import celery_app
from app.models import GithubAccount, Repo, TrafficDaily, TrafficReferrer
from app.services.github import GithubError, GithubRateLimitError
from app.services.traffic import save_account_traffic
from tests.fake_github import FakeGithub, connect

MONDAY, TUESDAY = date(2026, 12, 14), date(2026, 12, 15)


def days(*rows: tuple[date, int, int]) -> list[dict[str, object]]:
    return [
        {"timestamp": f"{day.isoformat()}T00:00:00Z", "count": count, "uniques": uniques}
        for day, count, uniques in rows
    ]


@pytest.fixture
def account(client: TestClient, db: Session, github: FakeGithub, logged_in: str) -> GithubAccount:
    connect(client)
    github.traffic = {
        "popular/views": {"views": days((MONDAY, 10, 4), (TUESDAY, 3, 2))},
        "popular/clones": {"clones": days((MONDAY, 5, 1), (TUESDAY, 0, 0))},
        "popular/popular/referrers": [{"referrer": "linkedin.com", "count": 7, "uniques": 3}],
        "small/views": {"views": days((MONDAY, 1, 1))},
    }
    return db.scalars(select(GithubAccount)).one()


def daily(db: Session, repo: str) -> list[tuple[date, int, int, int, int]]:
    query = (
        select(
            TrafficDaily.date,
            TrafficDaily.views,
            TrafficDaily.unique_views,
            TrafficDaily.clones,
            TrafficDaily.unique_clones,
        )
        .join(Repo, Repo.id == TrafficDaily.repo_id)
        .where(Repo.name == repo)
        .order_by(TrafficDaily.date)
    )
    return [(day, a, b, c, d) for day, a, b, c, d in db.execute(query)]


def referrers(db: Session) -> list[tuple[date, str, int, int]]:
    query = select(
        TrafficReferrer.date,
        TrafficReferrer.referrer,
        TrafficReferrer.count,
        TrafficReferrer.uniques,
    ).order_by(TrafficReferrer.referrer)
    return [(day, name, count, uniques) for day, name, count, uniques in db.execute(query)]


def test_one_row_per_repo_per_day(db: Session, account: GithubAccount) -> None:
    save_account_traffic(db, account.id)

    assert daily(db, "popular") == [(MONDAY, 10, 4, 5, 1), (TUESDAY, 3, 2, 0, 0)]
    assert daily(db, "small") == [(MONDAY, 1, 1, 0, 0)]
    assert referrers(db) == [(datetime.now(UTC).date(), "linkedin.com", 7, 3)]


def test_running_again_updates_the_same_rows(
    db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    save_account_traffic(db, account.id)
    github.traffic["popular/views"] = {"views": days((MONDAY, 10, 4), (TUESDAY, 8, 6))}
    github.traffic["popular/popular/referrers"] = [
        {"referrer": "google.com", "count": 2, "uniques": 2},
        {"referrer": "linkedin.com", "count": 9, "uniques": 4},
    ]
    save_account_traffic(db, account.id)

    assert daily(db, "popular") == [(MONDAY, 10, 4, 5, 1), (TUESDAY, 8, 6, 0, 0)]
    today = datetime.now(UTC).date()
    assert referrers(db) == [(today, "google.com", 2, 2), (today, "linkedin.com", 9, 4)]


def test_days_github_no_longer_returns_are_kept(
    db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    save_account_traffic(db, account.id)
    github.traffic["popular/views"] = {"views": days((TUESDAY, 3, 2))}
    github.traffic["popular/clones"] = {"clones": days((TUESDAY, 1, 1))}
    save_account_traffic(db, account.id)

    assert daily(db, "popular") == [(MONDAY, 10, 4, 5, 1), (TUESDAY, 3, 2, 1, 1)]


def test_day_missing_from_one_list_keeps_its_saved_numbers(
    db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    save_account_traffic(db, account.id)
    github.traffic["popular/clones"] = {"clones": []}
    save_account_traffic(db, account.id)

    assert daily(db, "popular")[0] == (MONDAY, 10, 4, 5, 1)


@pytest.mark.parametrize("status", [403, 404])
def test_repo_without_access_is_skipped(
    db: Session, github: FakeGithub, account: GithubAccount, status: int
) -> None:
    github.traffic_status["small"] = status
    save_account_traffic(db, account.id)

    assert daily(db, "small") == []
    assert len(daily(db, "popular")) == 2


def test_github_error_is_raised_for_a_retry(
    db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    github.traffic_status["popular"] = 500
    with pytest.raises(GithubError):
        save_account_traffic(db, account.id)


@pytest.mark.parametrize("status", [200, 403])
def test_low_allowance_stops_the_job(
    db: Session, github: FakeGithub, account: GithubAccount, status: int
) -> None:
    github.remaining = 0
    github.traffic_status = {"small": status, "popular": status}
    github.requests.clear()
    with pytest.raises(GithubRateLimitError):
        save_account_traffic(db, account.id)

    assert sum("/traffic/" in request.url.path for request in github.requests) == 1


def test_disconnected_account_is_skipped(client: TestClient, db: Session) -> None:
    save_account_traffic(db, 0)


def test_daily_job_saves_traffic_for_every_account(
    db: Session, account: GithubAccount, monkeypatch: pytest.MonkeyPatch
) -> None:
    @contextmanager
    def test_session() -> Iterator[Session]:
        yield db

    monkeypatch.setattr("app.jobs.SessionLocal", test_session)
    queued: list[int] = []
    monkeypatch.setattr(jobs.save_traffic_job, "delay", queued.append)
    jobs.save_all_traffic.apply()
    assert queued == [account.id]

    assert not jobs.save_traffic_job.apply(args=(account.id,)).failed()
    assert len(daily(db, "popular")) == 2


def test_traffic_job_is_scheduled_once_a_day() -> None:
    entry = celery_app.conf.beat_schedule["daily-traffic"]

    assert entry["task"] == jobs.save_all_traffic.name
    assert (len(entry["schedule"].hour), len(entry["schedule"].minute)) == (1, 1)
    assert entry["schedule"].remaining_estimate(datetime.now(UTC)) <= timedelta(days=1)


def test_disconnecting_deletes_traffic(
    client: TestClient, db: Session, account: GithubAccount
) -> None:
    save_account_traffic(db, account.id)
    client.delete("/github")

    for model in (TrafficDaily, TrafficReferrer):
        assert db.scalar(select(func.count()).select_from(model)) == 0

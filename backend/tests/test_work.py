from datetime import UTC, date, datetime, timedelta
from time import monotonic

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import FollowerCount, GithubAccount, Repo, ScheduledWork, TrafficDaily, User
from app.services import work
from app.services.checks import check_account
from app.services.github import GithubRateLimitError
from app.services.traffic import save_account_traffic
from tests.fake_github import FakeGithub, connect
from tests.helpers import Outbox


@pytest.fixture
def account(client: TestClient, db: Session, github: FakeGithub, logged_in: str) -> GithubAccount:
    day = {"timestamp": datetime.now(UTC).isoformat(), "count": 1, "uniques": 1}
    github.traffic = {f"{name}/views": {"views": [day]} for name in ("small", "popular")}
    connect(client)
    return db.scalars(select(GithubAccount)).one()


def rows(db: Session, account: GithubAccount) -> dict[str, ScheduledWork]:
    query = select(ScheduledWork).where(ScheduledWork.github_account_id == account.id)
    found = db.scalars(query.execution_options(populate_existing=True))
    return {row.kind: row for row in found}


def make_due(db: Session, account: GithubAccount, *kinds: str) -> None:
    for kind, row in rows(db, account).items():
        far = datetime.now(UTC) + timedelta(days=1)
        row.due_at = datetime.now(UTC) - timedelta(seconds=1) if kind in kinds else far
    db.commit()


def minutes_until(row: ScheduledWork) -> float:
    return (row.due_at - datetime.now(UTC)).total_seconds() / 60


def test_connecting_plans_everything_and_starts_soon(
    db: Session, account: GithubAccount, queued: list[float | None]
) -> None:
    planned = rows(db, account)

    assert set(planned) == {"check", "traffic", "digest", "weekly"}
    assert 1 < minutes_until(planned["check"]) <= 2
    assert 1 < minutes_until(planned["traffic"]) <= 2
    assert planned["weekly"].due_at.astimezone(UTC).weekday() == 0
    assert queued[-1] == 121


def test_only_due_work_is_done(db: Session, account: GithubAccount) -> None:
    make_due(db, account, "check")
    wait = work.run_due()

    assert db.scalar(select(func.count()).select_from(FollowerCount)) == 1
    assert db.scalar(select(func.count()).select_from(TrafficDaily)) == 0
    assert 49 < minutes_until(rows(db, account)["check"]) <= 50
    assert wait is not None and 49 * 60 < wait <= 50 * 60


def test_one_run_handles_every_user(
    client: TestClient, db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    for number in range(3):
        user = User(email=f"user{number}@example.com", password_hash="fake-hash")
        db.add(user)
        db.flush()
        other = GithubAccount(
            user_id=user.id,
            github_user_id=number,
            username=account.username,
            access_token=account.access_token,
        )
        db.add(other)
        db.flush()
        work.schedule_account(db, other.id)
        make_due(db, other, "check")
    make_due(db, account, "check")
    github.repos = []
    work.run_due()

    assert db.scalar(select(func.count()).select_from(FollowerCount)) == 4


def test_failed_check_is_tried_three_more_times(
    db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    github.followers_status = 500
    waits = []
    for _ in range(4):
        make_due(db, account, "check")
        work.run_due()
        waits.append(round(minutes_until(rows(db, account)["check"]) * 60))

    assert waits[:3] == [10, 20, 40]
    assert waits[3] == 50 * 60
    assert rows(db, account)["check"].failures == 0


def test_success_clears_earlier_failures(
    db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    github.followers_status = 500
    make_due(db, account, "check")
    work.run_due()
    assert rows(db, account)["check"].failures == 1

    github.followers_status = 200
    make_due(db, account, "check")
    work.run_due()
    assert rows(db, account)["check"].failures == 0


@pytest.mark.parametrize("header", ["retry-after", "x-ratelimit-reset"])
def test_github_decides_how_long_to_wait(
    db: Session, github: FakeGithub, account: GithubAccount, header: str
) -> None:
    reset = datetime.now(UTC) + timedelta(minutes=25)
    value = "1500" if header == "retry-after" else str(int(reset.timestamp()))
    github.limit_headers = {header: value, "x-ratelimit-remaining": "0"}
    make_due(db, account, "check")
    work.run_due()

    row = rows(db, account)["check"]
    assert 24.9 < minutes_until(row) <= 25
    assert row.failures == 0


def test_rate_limit_without_a_time_waits_an_hour() -> None:
    wait = GithubRateLimitError().retry_at - datetime.now(UTC)

    assert timedelta(minutes=59) < wait <= timedelta(hours=1)


def test_one_users_error_does_not_stop_the_others(
    db: Session, account: GithubAccount, monkeypatch: pytest.MonkeyPatch
) -> None:
    done: list[str] = []

    def check(db: Session, account_id: int, due_at: datetime, stop_at: float) -> bool:
        raise RuntimeError

    monkeypatch.setitem(work.HANDLERS, "check", check)

    def traffic(*args: object) -> bool:
        done.append("traffic")
        return True

    monkeypatch.setitem(work.HANDLERS, "traffic", traffic)
    make_due(db, account, "check", "traffic")
    work.run_due()

    assert done == ["traffic"]


def test_crash_leaves_work_for_later(
    db: Session, account: GithubAccount, monkeypatch: pytest.MonkeyPatch
) -> None:
    def crash(*args: object) -> bool:
        raise KeyboardInterrupt

    monkeypatch.setitem(work.HANDLERS, "check", crash)
    make_due(db, account, "check")
    with pytest.raises(KeyboardInterrupt):
        work.run_due()

    assert 14 < minutes_until(rows(db, account)["check"]) <= 15


def test_traffic_continues_where_it_stopped(db: Session, account: GithubAccount) -> None:
    today = datetime.now(UTC).date()
    assert save_account_traffic(db, account.id, today, stop_at=monotonic()) is False
    assert db.scalar(select(func.count()).select_from(TrafficDaily)) == 0

    repo = db.scalars(select(Repo).where(Repo.name == "small")).one()
    repo.traffic_saved_on = today
    db.commit()
    assert save_account_traffic(db, account.id, today) is True
    saved = db.scalars(select(Repo.name).join(TrafficDaily, TrafficDaily.repo_id == Repo.id))
    assert saved.all() == ["popular"]


def test_unfinished_work_goes_to_the_back_of_the_line(
    db: Session, account: GithubAccount, monkeypatch: pytest.MonkeyPatch
) -> None:
    order: list[str] = []

    def traffic(*args: object) -> bool:
        order.append("traffic")
        return order.count("traffic") == 2

    def check(*args: object) -> bool:
        order.append("check")
        return True

    monkeypatch.setitem(work.HANDLERS, "traffic", traffic)
    monkeypatch.setitem(work.HANDLERS, "check", check)
    make_due(db, account, "check", "traffic")
    rows(db, account)["traffic"].due_at -= timedelta(minutes=1)
    db.commit()
    work.run_due()

    assert order == ["traffic", "check", "traffic"]


def test_late_weekly_email_still_covers_its_week(
    db: Session, account: GithubAccount, monkeypatch: pytest.MonkeyPatch
) -> None:
    weeks: list[date] = []
    monkeypatch.setattr(work, "send_weekly_summary", lambda db, id, monday: weeks.append(monday))
    make_due(db, account, "weekly")
    rows(db, account)["weekly"].due_at = datetime(2026, 12, 14, 12, 20, tzinfo=UTC)
    db.commit()
    work.run_due()

    assert weeks == [date(2026, 12, 14)]
    assert rows(db, account)["weekly"].due_at > datetime.now(UTC)


@pytest.mark.parametrize(
    ("kind", "now", "expected"),
    [
        ("traffic", datetime(2026, 12, 21, 2, 29), datetime(2026, 12, 21, 2, 30)),
        ("traffic", datetime(2026, 12, 21, 2, 30), datetime(2026, 12, 22, 2, 30)),
        ("digest", datetime(2026, 12, 21, 13), datetime(2026, 12, 22, 12, 10)),
        ("weekly", datetime(2026, 12, 21, 12), datetime(2026, 12, 21, 12, 20)),
        ("weekly", datetime(2026, 12, 21, 13), datetime(2026, 12, 28, 12, 20)),
    ],
)
def test_next_slot(kind: str, now: datetime, expected: datetime) -> None:
    assert work.next_slot(kind, now.replace(tzinfo=UTC)) == expected.replace(tzinfo=UTC)


@pytest.mark.parametrize(("day", "emails_sent"), [(20, 1), (21, 0)])
def test_mondays_changes_wait_for_the_weekly_email(
    db: Session,
    github: FakeGithub,
    outbox: Outbox,
    account: GithubAccount,
    day: int,
    emails_sent: int,
) -> None:
    check_account(db, account.id)
    github.followers.append("cat")
    check_account(db, account.id)
    outbox.clear()
    work.HANDLERS["digest"](db, account.id, datetime(2026, 12, day, 12, 10, tzinfo=UTC), 0)

    assert len(outbox) == emails_sent

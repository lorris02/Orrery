from datetime import UTC, date, datetime, timedelta

import pytest
from _pytest.monkeypatch import MonkeyPatch
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import GithubAccount, Repo, TrafficDaily, TrafficReferrer
from app.services.checks import check_account
from app.services.github import GithubError, GithubRateLimitError
from app.services.traffic import save_account_traffic
from tests.fake_github import FakeGithub, connect, repo_json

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


@pytest.mark.parametrize("status", [301, 403, 404, 451])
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
    github.traffic_status["small"] = 500
    with pytest.raises(GithubError):
        save_account_traffic(db, account.id)

    assert len(daily(db, "popular")) == 2
    assert account.traffic_read_at is not None


def test_retry_only_reads_what_failed(
    db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    today = datetime.now(UTC).date()
    github.traffic_status["small"] = 500
    with pytest.raises(GithubError):
        save_account_traffic(db, account.id, today)
    github.traffic_status.clear()
    github.requests.clear()
    save_account_traffic(db, account.id, today)

    assert {request.url.path.split("/")[3] for request in github.requests} == {"small"}
    assert len(daily(db, "small")) == 1


def test_github_outage_stops_the_job_early(
    db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    github.repos = [repo_json(number, f"repo-{number}") for number in range(1, 21)]
    check_account(db, account.id)
    github.traffic_status = {f"repo-{number}": 500 for number in range(1, 21)}
    github.requests.clear()
    with pytest.raises(GithubError):
        save_account_traffic(db, account.id)

    assert len(github.requests) == 5


@pytest.mark.parametrize("status", [200, 500])
def test_time_limit_goes_on_only_after_progress(
    db: Session, github: FakeGithub, account: GithubAccount, status: int, monkeypatch: MonkeyPatch
) -> None:
    clock = iter([0, 10])
    monkeypatch.setattr("app.services.traffic.monotonic", lambda: next(clock))
    github.traffic_status = {"small": status, "popular": status}
    if status == 200:
        assert save_account_traffic(db, account.id, stop_at=5) is False
    else:
        with pytest.raises(GithubError):
            save_account_traffic(db, account.id, stop_at=5)


def test_repo_that_is_no_longer_public_is_not_read(
    db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    save_account_traffic(db, account.id)
    popular = github.repos.pop()
    check_account(db, account.id)
    github.requests.clear()
    save_account_traffic(db, account.id)

    assert not any("/popular/traffic/" in request.url.path for request in github.requests)
    assert len(daily(db, "popular")) == 2

    github.repos.append(popular)
    check_account(db, account.id)
    github.requests.clear()
    save_account_traffic(db, account.id)

    assert any("/popular/traffic/" in request.url.path for request in github.requests)


def test_repo_made_again_with_the_same_name_is_counted_once(
    db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    save_account_traffic(db, account.id)
    github.repos[1] = repo_json(9_000_000_001, "popular", stargazers_count=40)
    github.traffic["popular/views"] = {"views": days((date(2026, 12, 16), 7, 4))}
    check_account(db, account.id)
    save_account_traffic(db, account.id)

    assert [row[:2] for row in daily(db, "popular") if row[0].day == 16] == [
        (date(2026, 12, 16), 7)
    ]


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


def test_disconnecting_deletes_traffic(
    client: TestClient, db: Session, account: GithubAccount
) -> None:
    save_account_traffic(db, account.id)
    client.delete("/github")

    for model in (TrafficDaily, TrafficReferrer):
        assert db.scalar(select(func.count()).select_from(model)) == 0


def test_old_referrers_are_kept_for_one_day_in_14(
    db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    today = datetime.now(UTC).date()
    popular = db.scalars(select(Repo).where(Repo.name == "popular")).one()
    # GitHub can't read this one, so its rows must stay as they are.
    other = Repo(
        github_account_id=account.id,
        github_repo_id=99,
        name="gone",
        stars=0,
        forks=0,
        is_listed=False,
        synced_at=datetime.now(UTC),
    )
    db.add(other)
    db.flush()
    db.add_all(
        TrafficReferrer(
            repo_id=repo.id, date=today - timedelta(days=ago), referrer=name, count=1, uniques=1
        )
        for repo in (popular, other)
        for ago in range(1, 301)
        for name in ("a.example", "b.example")
    )
    db.commit()

    def kept(repo: Repo) -> list[int]:
        rows = db.execute(
            select(TrafficReferrer.date, func.count())
            .where(TrafficReferrer.repo_id == repo.id, TrafficReferrer.date < today)
            .group_by(TrafficReferrer.date)
        )
        days = {day: amount for day, amount in rows}
        assert set(days.values()) == {2}
        return sorted((today - day).days for day in days)

    save_account_traffic(db, account.id)
    first = kept(popular)
    save_account_traffic(db, account.id)

    assert kept(popular) == first
    assert first[:90] == list(range(1, 91))
    old = first[90:]
    assert len(old) in (15, 16)
    assert {later - earlier for earlier, later in zip(old, old[1:], strict=False)} == {14}
    assert len(kept(other)) == 300


def test_only_old_referrers_of_a_block_are_kept(
    db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    popular = db.scalars(select(Repo).where(Repo.name == "popular")).one()
    lonely = date(2026, 1, 5)
    db.add(
        TrafficReferrer(repo_id=popular.id, date=lonely, referrer="a.example", count=1, uniques=1)
    )
    db.commit()
    save_account_traffic(db, account.id)

    assert lonely in [row[0] for row in referrers(db)]

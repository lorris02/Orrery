from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.models import CurrentFollower, FollowerCount, FollowerEvent, GithubAccount, ScheduledWork
from app.services import work
from app.services.checks import check_account, follower_tracking
from tests.fake_github import FakeGithub, connect
from tests.helpers import Outbox


@pytest.fixture
def account(client: TestClient, db: Session, github: FakeGithub, logged_in: str) -> GithubAccount:
    github.followers = ["ann", "bob"]
    connect(client)
    account = db.scalars(select(GithubAccount)).one()
    check_account(db, account.id)
    return account


def events(db: Session) -> list[tuple[str, str | None, int]]:
    query = select(FollowerEvent.type, FollowerEvent.actor_login, FollowerEvent.amount)
    return [(kind, login, n) for kind, login, n in db.execute(query.order_by(FollowerEvent.id))]


def names(db: Session) -> set[str]:
    return set(db.scalars(select(CurrentFollower.follower_login)))


def follower_pages(github: FakeGithub) -> int:
    return sum(request.url.path.endswith("/followers") for request in github.requests)


def test_renamed_follower_is_not_a_change(
    db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    first_seen = select(CurrentFollower.first_seen).where(
        CurrentFollower.follower_github_id == 1001
    )
    github.follower_ids = {"cat": 1001}
    github.followers = ["ann", "bob", "cat"]
    check_account(db, account.id)
    seen = db.scalars(first_seen).one()
    github.follower_ids = {"cat-renamed": 1001}
    github.followers = ["ann", "bob", "cat-renamed"]
    check_account(db, account.id)

    assert events(db) == [("follow", "cat", 1)]
    assert names(db) == {"ann", "bob", "cat-renamed"}
    assert db.scalars(first_seen).one() == seen


def test_a_name_can_pass_to_someone_else(
    db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    github.follower_ids = {"ann-old": 1, "ann": 2}
    db.execute(
        update(CurrentFollower)
        .where(CurrentFollower.follower_login == "ann")
        .values(follower_github_id=1)
    )
    db.commit()
    github.followers = ["ann-old", "ann", "bob"]
    check_account(db, account.id)

    assert events(db) == [("follow", "ann", 1)]
    assert names(db) == {"ann-old", "ann", "bob"}


def test_followers_saved_without_an_id_are_matched_by_name(
    db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    db.execute(update(CurrentFollower).values(follower_github_id=None))
    db.commit()
    check_account(db, account.id)

    assert events(db) == []
    query = select(func.count()).where(CurrentFollower.follower_github_id.is_(None))
    assert db.scalar(query) == 0


def test_person_left_out_of_the_list_is_not_an_unfollow(
    db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    github.followers, github.left_out = ["ann"], {"bob"}
    check_account(db, account.id)

    assert events(db) == []
    assert names(db) == {"ann", "bob"}


def test_many_missing_at_once_wait_for_the_next_check(
    db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    crowd = [f"user-{n}" for n in range(25)]
    github.followers += crowd
    check_account(db, account.id)
    before = len(events(db))

    github.followers = ["ann", "bob"]
    check_account(db, account.id)
    assert len(events(db)) == before
    github.followers = ["ann", "bob", "user-0"]
    check_account(db, account.id)

    unfollows = {login for kind, login, _ in events(db) if kind == "unfollow"}
    assert unfollows == set(crowd) - {"user-0"}
    assert names(db) == {"ann", "bob", "user-0"}


@pytest.mark.parametrize(
    ("followers", "tracking"),
    [(0, "hourly"), (5_000, "hourly"), (5_001, "daily"), (50_000, "daily"), (50_001, "count")],
)
def test_large_accounts_are_tracked_differently(followers: int, tracking: str) -> None:
    assert follower_tracking(followers) == tracking


def test_large_account_names_are_read_once_a_day(
    client: TestClient, db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    github.follower_total = 6_000
    github.followers.append("cat")
    github.requests.clear()
    check_account(db, account.id)
    assert (follower_pages(github), events(db)) == (0, [])
    assert db.scalars(select(FollowerCount.count)).one() == 6_000
    assert client.get("/github").json()["follower_tracking"] == "daily"

    assert account.followers_read_at is not None
    account.followers_read_at -= timedelta(hours=23)
    db.commit()
    check_account(db, account.id)
    assert events(db) == [("follow", "cat", 1)]


def test_very_large_account_only_counts(
    client: TestClient, db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    github.follower_total = 60_000
    check_account(db, account.id)
    github.requests.clear()
    github.follower_total = 60_120
    check_account(db, account.id)
    github.follower_total = 60_100
    check_account(db, account.id)

    assert follower_pages(github) == 0
    assert events(db)[-2:] == [("follow", None, 120), ("unfollow", None, 20)]
    assert names(db) == set()
    assert client.get("/github").json()["follower_tracking"] == "count"
    assert client.get("/dashboard/summary").json()["followers"] == 60_100


def test_going_back_to_names_starts_fresh(
    db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    github.follower_total = 60_000
    check_account(db, account.id)
    before = events(db)
    github.follower_total = None
    github.followers = ["dan"]
    check_account(db, account.id)

    assert events(db) == before
    assert names(db) == {"dan"}


def run_check(db: Session) -> None:
    due = datetime.now(UTC) - timedelta(seconds=1)
    db.execute(update(ScheduledWork).where(ScheduledWork.kind == "check").values(due_at=due))
    db.commit()
    work.run_due()


def test_removed_access_stops_tracking_and_tells_the_user_once(
    client: TestClient, db: Session, github: FakeGithub, outbox: Outbox, account: GithubAccount
) -> None:
    outbox.clear()
    github.revoked = True
    for _ in range(work.LOST_AFTER_TRIES - 1):
        run_check(db)
    assert client.get("/github").json()["needs_reconnect"] is False
    run_check(db)

    assert client.get("/github").json()["needs_reconnect"] is True
    assert client.get("/dashboard/summary").json()["needs_reconnect"] is True
    assert ["Reconnect" in subject for _, subject, _ in outbox] == [True]
    github.requests.clear()
    run_check(db)
    assert github.requests == []


def test_no_notice_by_email_when_email_is_off(
    client: TestClient, db: Session, github: FakeGithub, outbox: Outbox, account: GithubAccount
) -> None:
    client.patch("/settings/notifications", json={"email_enabled": False})
    outbox.clear()
    github.revoked = True
    for _ in range(work.LOST_AFTER_TRIES):
        run_check(db)

    assert outbox == []
    assert client.get("/github").json()["needs_reconnect"] is True


def test_reconnecting_starts_tracking_again(
    client: TestClient, db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    github.revoked = True
    for _ in range(work.LOST_AFTER_TRIES):
        run_check(db)
    github.revoked = False
    github.followers.append("cat")
    connect(client)
    run_check(db)

    assert client.get("/github").json()["needs_reconnect"] is False
    assert events(db) == [("follow", "cat", 1)]


def test_expired_renewal_token_counts_as_lost_access(
    client: TestClient, db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    github.refresh_works = False
    account.token_expires_at = datetime.now(UTC) - timedelta(hours=1)
    db.commit()
    for _ in range(work.LOST_AFTER_TRIES):
        run_check(db)

    assert client.get("/github").json()["needs_reconnect"] is True


def test_github_outage_is_not_lost_access(
    client: TestClient, db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    github.api_status = 500
    for _ in range(5):
        run_check(db)

    assert client.get("/github").json()["needs_reconnect"] is False

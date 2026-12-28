from datetime import UTC, datetime, time, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models import Email, FollowerEvent, GithubAccount, NotificationSettings, Repo, RepoEvent
from app.services import alerts, emails
from app.services.alerts import send_alerts, send_digest
from app.services.changes import describe, load_history
from app.services.checks import check_account
from tests.fake_github import FakeGithub, connect, repo_json
from tests.helpers import Outbox

SETTINGS = "/settings/notifications"
DEFAULTS = {
    "new_followers": True,
    "lost_followers": True,
    "new_stars": True,
    "lost_stars": True,
    "new_forks": True,
    "email_enabled": True,
    "email_refused": False,
    "email_mode": "daily",
    "in_app_mode": "instant",
}
NOON = datetime(2026, 12, 16, 12, tzinfo=UTC)
START = NOON - timedelta(hours=12)


@pytest.fixture
def account(
    client: TestClient, db: Session, github: FakeGithub, outbox: Outbox, logged_in: str
) -> GithubAccount:
    github.followers = ["ann", "bob"]
    connect(client)
    account = db.scalars(select(GithubAccount)).one()
    check_account(db, account.id)
    outbox.clear()
    return account


@pytest.fixture
def small(db: Session, account: GithubAccount) -> Repo:
    return db.scalars(select(Repo).where(Repo.name == "small")).one()


def change_settings(client: TestClient, **changes: object) -> None:
    assert client.patch(SETTINGS, json=changes).status_code == 200


def let_a_day_pass(db: Session) -> None:
    earlier = FollowerEvent.detected_at - timedelta(days=1)
    db.execute(update(FollowerEvent).values(detected_at=earlier))
    db.commit()


def all_four_changes(db: Session, github: FakeGithub, account: GithubAccount) -> None:
    github.followers = ["ann"]
    check_account(db, account.id)
    let_a_day_pass(db)
    github.followers = ["ann", "cat"]
    github.repos = [
        repo_json(1, "small", stargazers_count=0),
        repo_json(9_000_000_000, "popular", stargazers_count=42),
    ]
    check_account(db, account.id)


def shown(client: TestClient) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = client.get("/notifications").json()["notifications"]
    return items


def follower(db: Session, account: GithubAccount, kind: str, login: str, at: datetime) -> None:
    db.add(
        FollowerEvent(github_account_id=account.id, type=kind, actor_login=login, detected_at=at)
    )
    db.commit()


def texts(
    db: Session, account: GithubAccount, since: datetime = START, until: datetime = NOON
) -> list[str]:
    history = load_history(db, account.id, since)
    return [describe(change) for change in history.between(since, until)]


def test_everything_is_on_by_default(client: TestClient, logged_in: str) -> None:
    response = client.get(SETTINGS)

    assert response.status_code == 200
    assert response.json() == DEFAULTS


def test_settings_are_saved_one_at_a_time(client: TestClient, logged_in: str) -> None:
    response = client.patch(SETTINGS, json={"new_stars": False})

    assert response.json() == DEFAULTS | {"new_stars": False}
    change_settings(client, in_app_mode="daily", email_mode="instant")
    assert client.get(SETTINGS).json() == DEFAULTS | {
        "new_stars": False,
        "in_app_mode": "daily",
        "email_mode": "instant",
    }


@pytest.mark.parametrize(
    "body", [{"in_app_mode": "weekly"}, {"email_mode": "weekly"}, {"unknown": True}]
)
def test_invalid_settings_are_rejected(
    client: TestClient, logged_in: str, body: dict[str, object]
) -> None:
    assert client.patch(SETTINGS, json=body).status_code == 422


def test_settings_need_login(client: TestClient) -> None:
    assert client.get(SETTINGS).status_code == 401
    assert client.patch(SETTINGS, json={"new_stars": False}).status_code == 401


@pytest.mark.parametrize(
    ("logins", "text"),
    [
        (["ann"], "ann followed you"),
        (["ann", "bob"], "ann and bob followed you"),
        (["ann", "bob", "cat"], "ann, bob and cat followed you"),
        (["ann", "bob", "cat", "dan"], "ann, bob, cat and 1 other followed you"),
        (["ann", "bob", "cat", "dan", "eve"], "ann, bob, cat and 2 others followed you"),
    ],
)
def test_new_followers_are_one_change(
    db: Session, account: GithubAccount, logins: list[str], text: str
) -> None:
    for minute, login in enumerate(logins):
        follower(db, account, "follow", login, START + timedelta(minutes=minute + 1))

    assert texts(db, account) == [text]


def test_counted_followers_have_no_names(db: Session, account: GithubAccount) -> None:
    for kind, amount in (("follow", 120), ("unfollow", 20)):
        db.add(
            FollowerEvent(
                github_account_id=account.id,
                type=kind,
                amount=amount,
                detected_at=NOON - timedelta(hours=1),
            )
        )
    db.commit()

    assert texts(db, account) == ["100 people followed you"]


def test_lost_follower_is_held_for_a_day(db: Session, account: GithubAccount) -> None:
    follower(db, account, "unfollow", "bob", NOON - timedelta(hours=1))

    assert texts(db, account) == []
    tomorrow = NOON + timedelta(days=1)
    assert texts(db, account, NOON, tomorrow) == ["bob unfollowed you"]
    assert texts(db, account, tomorrow, tomorrow + timedelta(days=1)) == []


def test_quick_refollow_shows_nothing(db: Session, account: GithubAccount) -> None:
    follower(db, account, "unfollow", "bob", NOON - timedelta(hours=3))
    follower(db, account, "follow", "bob", NOON - timedelta(hours=1))

    assert texts(db, account) == []
    assert texts(db, account, NOON, NOON + timedelta(days=2)) == []


@pytest.mark.parametrize(("days", "expected"), [(29, []), (31, ["bob followed you"])])
def test_refollow_within_30_days_is_not_new(
    db: Session, account: GithubAccount, days: int, expected: list[str]
) -> None:
    back = NOON - timedelta(hours=1)
    follower(db, account, "unfollow", "bob", back - timedelta(days=days))
    follower(db, account, "follow", "bob", back)

    assert texts(db, account) == expected


def test_new_follower_who_left_and_came_back_is_shown_once(
    db: Session, account: GithubAccount
) -> None:
    for hours, kind in ((3, "follow"), (2, "unfollow"), (1, "follow")):
        follower(db, account, kind, "cat", NOON - timedelta(hours=hours))

    assert texts(db, account) == ["cat followed you"]


def test_follower_who_left_the_same_day_is_not_shown(db: Session, account: GithubAccount) -> None:
    follower(db, account, "follow", "cat", NOON - timedelta(hours=3))
    follower(db, account, "unfollow", "cat", NOON - timedelta(hours=1))

    assert texts(db, account) == []
    assert texts(db, account, NOON, NOON + timedelta(days=2)) == []


@pytest.mark.parametrize(
    ("won", "lost", "expected"),
    [
        (5, 2, ["small got 3 new stars"]),
        (2, 3, ["small lost 1 star"]),
        (1, 1, []),
    ],
)
def test_stars_are_the_difference(
    db: Session, account: GithubAccount, small: Repo, won: int, lost: int, expected: list[str]
) -> None:
    at = NOON - timedelta(hours=1)
    db.add_all(
        [
            RepoEvent(repo_id=small.id, type="star", amount=won, happened_at=at),
            RepoEvent(repo_id=small.id, type="unstar", amount=lost, happened_at=at),
        ]
    )
    db.commit()

    assert texts(db, account) == expected


def test_a_day_of_forks_is_one_notification(
    client: TestClient, db: Session, github: FakeGithub, outbox: Outbox, account: GithubAccount
) -> None:
    before = int(str(github.repos[0]["forks_count"]))
    for forks in range(before + 1, before + 13):
        github.repos = [repo_json(1, "small", forks_count=forks)]
        check_account(db, account.id)

    [item] = shown(client)
    assert (item["type"], item["data"]["repo"], item["data"]["amount"]) == ("fork", "small", 12)
    assert outbox == []


def test_growing_notification_becomes_unread_again(
    client: TestClient, db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    github.followers.append("cat")
    check_account(db, account.id)
    client.patch(f"/notifications/{shown(client)[0]['id']}")
    check_account(db, account.id)
    assert client.get("/notifications").json()["unread_count"] == 0

    github.followers.append("dan")
    check_account(db, account.id)
    [item] = shown(client)
    assert item["read_at"] is None
    assert item["data"]["logins"] == ["cat", "dan"]


def test_notification_disappears_when_the_change_is_undone(
    client: TestClient, db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    stars = int(str(github.repos[0]["stargazers_count"]))
    for count in (stars + 1, stars):
        github.repos = [repo_json(1, "small", stargazers_count=count)]
        check_account(db, account.id)
        assert len(shown(client)) == count - stars


def test_at_most_20_notifications_a_day(
    client: TestClient, db: Session, account: GithubAccount
) -> None:
    now = datetime.now(UTC)
    repos = [
        Repo(
            github_account_id=account.id,
            github_repo_id=100 + n,
            name=f"repo-{n}",
            stars=0,
            forks=0,
            synced_at=now,
        )
        for n in range(1, 26)
    ]
    db.add_all(repos)
    db.flush()
    db.add_all(
        RepoEvent(repo_id=repo.id, type="star", amount=n, happened_at=now)
        for n, repo in enumerate(repos, start=1)
    )
    db.commit()
    send_alerts(db, account)

    items = (
        shown(client)
        + client.get("/notifications", params={"limit": 50}).json()["notifications"][20:]
    )
    assert len(items) == 21
    [more] = [item for item in items if item["type"] == "more"]
    assert more["data"]["amount"] == 5
    amounts = {item["data"]["amount"] for item in items if item["type"] == "star"}
    assert amounts == set(range(6, 26))


@pytest.mark.parametrize(
    ("setting", "kind", "text"),
    [
        ("new_followers", "follow", "cat"),
        ("lost_followers", "unfollow", "bob"),
        ("new_stars", "star", "popular"),
        ("lost_stars", "unstar", "small"),
    ],
)
def test_turning_a_type_off_stops_it(
    client: TestClient,
    db: Session,
    github: FakeGithub,
    outbox: Outbox,
    account: GithubAccount,
    setting: str,
    kind: str,
    text: str,
) -> None:
    change_settings(client, **{setting: False})
    all_four_changes(db, github, account)
    send_digest(db, account.user_id)

    kinds = {item["type"] for item in shown(client)}
    assert kinds == {"follow", "unfollow", "star", "unstar"} - {kind}
    assert text not in outbox[0][2]


def test_turning_forks_off_stops_them(
    client: TestClient, db: Session, github: FakeGithub, outbox: Outbox, account: GithubAccount
) -> None:
    change_settings(client, new_forks=False)
    github.repos = [repo_json(1, "small", forks_count=3)]
    check_account(db, account.id)
    send_digest(db, account.user_id)

    assert shown(client) == []
    assert outbox == []


def test_one_email_a_day_lists_every_change(
    client: TestClient,
    db: Session,
    github: FakeGithub,
    outbox: Outbox,
    account: GithubAccount,
    logged_in: str,
) -> None:
    all_four_changes(db, github, account)
    assert outbox == []
    send_digest(db, account.user_id)
    send_digest(db, account.user_id)

    [(to, subject, body)] = outbox
    assert to == logged_in
    assert "daily" in subject.lower()
    for line in ("cat followed you", "bob unfollowed you", "popular got 2", "small lost 1"):
        assert line in body
    assert "/settings" in body


def test_no_changes_send_no_email(db: Session, outbox: Outbox, account: GithubAccount) -> None:
    check_account(db, account.id)
    send_digest(db, account.user_id)

    assert outbox == []


def test_long_email_is_cut_after_20_lines(
    db: Session, outbox: Outbox, account: GithubAccount
) -> None:
    changes = [{"type": "star", "repo_id": n, "repo": f"r{n}", "amount": 1} for n in range(25)]
    body = alerts.list_changes(changes)

    assert body.count("\n- r") + body.startswith("- r") == 20
    assert "5 more" in body


def test_email_off_keeps_in_app_alerts(
    client: TestClient, db: Session, github: FakeGithub, outbox: Outbox, account: GithubAccount
) -> None:
    change_settings(client, email_enabled=False)
    all_four_changes(db, github, account)
    send_digest(db, account.user_id)

    assert outbox == []
    assert len(shown(client)) == 4


def test_turning_email_on_does_not_send_old_changes(
    client: TestClient, db: Session, github: FakeGithub, outbox: Outbox, account: GithubAccount
) -> None:
    change_settings(client, email_enabled=False)
    github.followers.append("cat")
    check_account(db, account.id)
    change_settings(client, email_enabled=True)
    send_digest(db, account.user_id)

    assert outbox == []


def test_instant_emails_stop_after_four_a_day(
    client: TestClient, db: Session, github: FakeGithub, outbox: Outbox, account: GithubAccount
) -> None:
    change_settings(client, email_mode="instant")
    for n in range(6):
        github.followers.append(f"new-{n}")
        check_account(db, account.id)
        emails.send_waiting()

    assert [subject for _, subject, _ in outbox] == [f"new-{n} followed you" for n in range(4)]
    db.execute(update(Email).values(created_at=Email.created_at - timedelta(days=1)))
    db.commit()
    check_account(db, account.id)
    assert "new-4 and new-5 followed you" in outbox[-1][2]


def test_email_that_was_not_sent_joins_the_next_one(
    client: TestClient, db: Session, github: FakeGithub, outbox: Outbox, account: GithubAccount
) -> None:
    for login in ("cat", "dan"):
        github.followers.append(login)
        check_account(db, account.id)
        send_digest(db, account.user_id)

    waiting = select(Email).where(Email.kind == "alert", Email.state == "waiting")
    assert len(db.scalars(waiting).all()) == 1
    assert "cat and dan followed you" in outbox[-1][2]


def test_daily_mode_sends_one_summary(
    client: TestClient, db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    change_settings(client, in_app_mode="daily")
    github.followers.append("cat")
    check_account(db, account.id)
    github.repos = [repo_json(1, "small", stargazers_count=3)]
    check_account(db, account.id)
    assert shown(client) == []

    send_digest(db, account.user_id)
    send_digest(db, account.user_id)

    [item] = shown(client)
    assert item["type"] == "summary"
    changes = item["data"]["changes"]
    assert [(change["type"], change["logins"], change["amount"]) for change in changes] == [
        ("follow", ["cat"], 1),
        ("star", [], 2),
    ]


def test_next_summary_only_has_newer_changes(
    client: TestClient, db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    change_settings(client, in_app_mode="daily")
    for login in ("cat", "dan"):
        github.followers.append(login)
        check_account(db, account.id)
        send_digest(db, account.user_id)

    latest = shown(client)[0]["data"]["changes"]
    assert [change["logins"] for change in latest] == [["dan"]]


def test_changes_before_daily_mode_are_not_repeated(
    client: TestClient, db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    github.followers.append("cat")
    check_account(db, account.id)
    change_settings(client, in_app_mode="daily")
    send_digest(db, account.user_id)

    assert [item["type"] for item in shown(client)] == ["follow"]


def test_switching_modes_shows_every_change_once(
    client: TestClient, db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    for mode, login in (("instant", "cat"), ("daily", "dan"), ("instant", "eve")):
        change_settings(client, in_app_mode=mode)
        github.followers.append(login)
        check_account(db, account.id)

    found = [
        change["logins"]
        for item in shown(client)
        for change in item["data"].get("changes", [item["data"]])
    ]
    assert found == [["eve"], ["dan"], ["cat"]]


def test_no_settings_row_is_needed(db: Session, account: GithubAccount) -> None:
    db.query(NotificationSettings).delete()
    db.commit()
    send_digest(db, account.user_id)


def waiting(db: Session) -> list[str]:
    return list(db.scalars(select(Email.subject).where(Email.state == "waiting")))


def star(db: Session, repo: Repo, amount: int) -> None:
    now = datetime.now(UTC)
    db.add(RepoEvent(repo_id=repo.id, type="star", amount=amount, happened_at=now))
    db.commit()


def test_turning_emails_off_drops_the_waiting_ones(
    client: TestClient, db: Session, account: GithubAccount, small: Repo, outbox: Outbox
) -> None:
    star(db, small, 50)
    send_digest(db, account.user_id)
    assert len(waiting(db)) == 1
    change_settings(client, email_enabled=False)
    assert waiting(db) == []

    change_settings(client, email_enabled=True)
    outbox.clear()
    star(db, small, 2)
    send_digest(db, account.user_id)
    assert "small got 2 new stars" in outbox[0][2]


def test_turning_a_type_off_takes_it_out_of_a_waiting_email(
    client: TestClient, db: Session, account: GithubAccount, small: Repo, outbox: Outbox
) -> None:
    star(db, small, 5)
    now = datetime.now(UTC)
    db.add(RepoEvent(repo_id=small.id, type="fork", amount=1, happened_at=now))
    db.commit()
    send_digest(db, account.user_id)
    change_settings(client, new_forks=False)
    assert waiting(db) == []
    outbox.clear()
    send_digest(db, account.user_id)

    assert "5 new stars" in outbox[0][2]
    assert "fork" not in outbox[0][2]


@pytest.mark.parametrize("mailed", [True, False])
def test_loss_is_mailed_when_the_follow_was(
    db: Session, account: GithubAccount, outbox: Outbox, mailed: bool
) -> None:
    # At noon, so the follow three hours earlier is always on the same day.
    left = datetime.combine(datetime.now(UTC).date() - timedelta(days=2), time(12), UTC)
    follow_at = left - timedelta(hours=3)
    for kind, at in (("follow", follow_at), ("unfollow", left)):
        db.add(
            FollowerEvent(
                github_account_id=account.id,
                type=kind,
                actor_login="cat",
                actor_github_id=77,
                detected_at=at,
            )
        )
    if mailed:
        at = left - timedelta(hours=1)
        db.add(
            Email(
                user_id=account.user_id,
                kind="alert",
                subject="cat followed you",
                state="sent",
                next_try_at=at,
                created_at=at,
                sent_at=at,
            )
        )
    alerts.get_settings(db, account.user_id).email_from = left - timedelta(minutes=30)
    db.commit()
    send_digest(db, account.user_id)

    assert ["cat unfollowed you" in body for _, _, body in outbox] == ([True] if mailed else [])


def test_reconnecting_drops_the_reconnect_notice(
    client: TestClient, db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    account.access_lost_at = datetime.now(UTC)
    emails.add(db, account.user_id, "notice", "Reconnect GitHub to keep tracking", "x")
    db.commit()
    connect(client)

    assert waiting(db) == []

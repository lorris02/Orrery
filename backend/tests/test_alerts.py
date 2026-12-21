from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

import pytest
from fastapi.testclient import TestClient
from kombu.exceptions import OperationalError
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import jobs
from app.celery_app import celery_app
from app.models import FollowerEvent, GithubAccount, Notification
from app.services.alerts import send_summary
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
    "in_app_mode": "instant",
}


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


def change_settings(client: TestClient, **changes: object) -> None:
    assert client.patch(SETTINGS, json=changes).status_code == 200


def all_four_changes(github: FakeGithub) -> None:
    github.followers = ["ann", "cat"]
    github.repos = [
        repo_json(1, "small", stargazers_count=0),
        repo_json(9_000_000_000, "popular", stargazers_count=42),
    ]


def shown(client: TestClient) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = client.get("/notifications").json()["notifications"]
    return items


def test_everything_is_on_by_default(client: TestClient, logged_in: str) -> None:
    response = client.get(SETTINGS)

    assert response.status_code == 200
    assert response.json() == DEFAULTS


def test_settings_are_saved_one_at_a_time(client: TestClient, logged_in: str) -> None:
    response = client.patch(SETTINGS, json={"new_stars": False})

    assert response.json() == DEFAULTS | {"new_stars": False}
    change_settings(client, in_app_mode="daily")
    assert client.get(SETTINGS).json() == DEFAULTS | {"new_stars": False, "in_app_mode": "daily"}


@pytest.mark.parametrize("body", [{"in_app_mode": "weekly"}, {"unknown": True}])
def test_invalid_settings_are_rejected(
    client: TestClient, logged_in: str, body: dict[str, object]
) -> None:
    assert client.patch(SETTINGS, json=body).status_code == 422


def test_settings_need_login(client: TestClient) -> None:
    assert client.get(SETTINGS).status_code == 401
    assert client.patch(SETTINGS, json={"new_stars": False}).status_code == 401


def test_one_email_lists_every_change(
    client: TestClient,
    db: Session,
    github: FakeGithub,
    outbox: Outbox,
    account: GithubAccount,
    logged_in: str,
) -> None:
    all_four_changes(github)
    check_account(db, account.id)

    [(to, subject, body)] = outbox
    assert to == logged_in
    assert "4" in subject
    for line in ("cat followed you", "bob unfollowed you", "popular got 2", "small lost 1"):
        assert line in body
    assert "/settings" in body
    assert db.scalars(select(Notification.emailed_at)).all().count(None) == 0


def test_new_forks_are_shown_and_emailed(
    client: TestClient, db: Session, github: FakeGithub, outbox: Outbox, account: GithubAccount
) -> None:
    github.repos = [repo_json(1, "small", forks_count=3)]
    check_account(db, account.id)

    [item] = shown(client)
    assert (item["type"], item["data"]["repo"], item["data"]["amount"]) == ("fork", "small", 1)
    assert "small got 1 new fork" in outbox[0][1]


def test_turning_forks_off_stops_them(
    client: TestClient, db: Session, github: FakeGithub, outbox: Outbox, account: GithubAccount
) -> None:
    change_settings(client, new_forks=False)
    github.repos = [repo_json(1, "small", forks_count=3)]
    check_account(db, account.id)

    assert shown(client) == []
    assert outbox == []


def test_daily_summary_includes_forks(
    client: TestClient, db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    change_settings(client, in_app_mode="daily")
    github.repos = [repo_json(1, "small", forks_count=3)]
    check_account(db, account.id)
    send_summary(db, account.user_id)

    [change] = shown(client)[0]["data"]["changes"]
    assert (change["type"], change["amount"]) == ("fork", 1)


def test_no_changes_send_no_email(db: Session, outbox: Outbox, account: GithubAccount) -> None:
    check_account(db, account.id)

    assert outbox == []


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
    all_four_changes(github)
    check_account(db, account.id)

    kinds = {item["type"] for item in shown(client)}
    assert kinds == {"follow", "unfollow", "star", "unstar"} - {kind}
    assert text not in outbox[0][2]


def test_email_off_keeps_in_app_alerts(
    client: TestClient, db: Session, github: FakeGithub, outbox: Outbox, account: GithubAccount
) -> None:
    change_settings(client, email_enabled=False)
    all_four_changes(github)
    check_account(db, account.id)

    assert outbox == []
    assert len(shown(client)) == 4
    assert set(db.scalars(select(Notification.emailed_at))) == {None}


def test_changes_are_kept_for_a_retry_when_the_queue_is_down(
    db: Session,
    github: FakeGithub,
    outbox: Outbox,
    account: GithubAccount,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fail(to: str, subject: str, body: str) -> None:
        raise OperationalError

    github.followers.append("cat")
    with monkeypatch.context() as broken:
        broken.setattr("app.services.alerts.send_email", fail)
        with pytest.raises(OperationalError):
            check_account(db, account.id)
        db.rollback()
    assert db.scalar(select(func.count()).select_from(FollowerEvent)) == 0

    check_account(db, account.id)
    assert len(outbox) == 1


def test_daily_mode_sends_one_summary(
    client: TestClient, db: Session, github: FakeGithub, outbox: Outbox, account: GithubAccount
) -> None:
    change_settings(client, in_app_mode="daily")
    github.followers.append("cat")
    check_account(db, account.id)
    github.repos = [repo_json(1, "small", stargazers_count=3)]
    check_account(db, account.id)
    assert shown(client) == []
    assert outbox == []

    send_summary(db, account.user_id)
    send_summary(db, account.user_id)

    [item] = shown(client)
    assert item["type"] == "summary"
    changes = item["data"]["changes"]
    assert [(change["type"], change["login"], change["amount"]) for change in changes] == [
        ("follow", "cat", None),
        ("star", None, 2),
    ]
    [(_, subject, body)] = outbox
    assert "daily" in subject.lower()
    assert "cat followed you" in body
    assert "small got 2 new stars" in body


def test_next_summary_only_has_newer_changes(
    client: TestClient, db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    change_settings(client, in_app_mode="daily")
    for login in ("cat", "dan"):
        github.followers.append(login)
        check_account(db, account.id)
        send_summary(db, account.user_id)

    latest = shown(client)[0]["data"]["changes"]
    assert [change["login"] for change in latest] == ["dan"]


def test_summary_leaves_out_types_that_are_off(
    client: TestClient, db: Session, github: FakeGithub, outbox: Outbox, account: GithubAccount
) -> None:
    change_settings(client, in_app_mode="daily", new_stars=False, email_enabled=False)
    all_four_changes(github)
    check_account(db, account.id)
    send_summary(db, account.user_id)

    [item] = shown(client)
    kinds = {change["type"] for change in item["data"]["changes"]}
    assert kinds == {"follow", "unfollow", "unstar"}
    assert outbox == []


def test_changes_before_daily_mode_are_not_repeated(
    client: TestClient, db: Session, github: FakeGithub, account: GithubAccount
) -> None:
    github.followers.append("cat")
    check_account(db, account.id)
    change_settings(client, in_app_mode="daily")
    send_summary(db, account.user_id)

    assert [item["type"] for item in shown(client)] == ["follow"]


def test_switching_to_instant_sends_what_was_waiting(
    client: TestClient, db: Session, github: FakeGithub, outbox: Outbox, account: GithubAccount
) -> None:
    change_settings(client, in_app_mode="daily")
    github.followers.append("cat")
    check_account(db, account.id)
    change_settings(client, in_app_mode="instant")

    assert [item["type"] for item in shown(client)] == ["summary"]
    assert len(outbox) == 1
    send_summary(db, account.user_id)
    assert len(shown(client)) == 1


def test_daily_job_only_queues_users_in_daily_mode(
    client: TestClient, db: Session, account: GithubAccount, monkeypatch: pytest.MonkeyPatch
) -> None:
    @contextmanager
    def test_session() -> Iterator[Session]:
        yield db

    monkeypatch.setattr("app.jobs.SessionLocal", test_session)
    queued: list[int] = []
    monkeypatch.setattr(jobs.send_summary_job, "delay", queued.append)

    client.get(SETTINGS)
    jobs.send_all_summaries.apply()
    assert queued == []

    change_settings(client, in_app_mode="daily")
    jobs.send_all_summaries.apply()
    assert queued == [account.user_id]
    assert not jobs.send_summary_job.apply(args=(account.user_id,)).failed()


def test_summaries_are_scheduled_once_a_day() -> None:
    entry = celery_app.conf.beat_schedule["daily-summaries"]

    assert entry["task"] == jobs.send_all_summaries.name
    assert (len(entry["schedule"].hour), len(entry["schedule"].minute)) == (1, 1)

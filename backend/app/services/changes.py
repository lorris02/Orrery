from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import FollowerEvent, Repo, RepoEvent

Change = dict[str, Any]

NAMES_SHOWN = 3
UNFOLLOW_DELAY = timedelta(hours=24)
REFOLLOW_WITHIN = timedelta(days=30)


@dataclass
class PersonEvent:
    type: str
    login: str
    at: datetime


@dataclass
class CountEvent:
    type: str
    amount: int
    at: datetime


@dataclass
class RepoChange(CountEvent):
    repo_id: int
    repo: str


@dataclass
class History:
    people: list[list[PersonEvent]]
    totals: list[CountEvent]
    repos: list[RepoChange]
    # When earlier emails were written, for the ones that build on them.
    reported_at: Sequence[datetime] = ()

    def between(self, since: datetime, until: datetime) -> list[Change]:
        """What changed after `since` and up to `until`, one entry per type and repo."""
        return self._followers(since, until) + self._repos(since, until)

    def _followers(self, since: datetime, until: datetime) -> list[Change]:
        came: list[PersonEvent] = []
        left: list[PersonEvent] = []
        for events in self.people:
            known = [event for event in events if event.at <= until]
            if new := _new_follower(known, since):
                came.append(new)
            if lost := _lost_follower(known, since, until, self.reported_at):
                left.append(lost)
        total = _difference((event for event in self.totals if since < event.at <= until), "follow")
        return _people_change("follow", came, max(total, 0)) + _people_change(
            "unfollow", left, max(-total, 0)
        )

    def _repos(self, since: datetime, until: datetime) -> list[Change]:
        by_repo: dict[int, list[RepoChange]] = defaultdict(list)
        for event in self.repos:
            if since < event.at <= until:
                by_repo[event.repo_id].append(event)
        changes = []
        for repo_id, events in by_repo.items():
            stars = _difference((event for event in events if event.type != "fork"), "star")
            forks = sum(event.amount for event in events if event.type == "fork")
            for kind, amount in (("star", stars), ("unstar", -stars), ("fork", forks)):
                if amount > 0:
                    changes.append(
                        {
                            "type": kind,
                            "repo_id": repo_id,
                            "repo": events[0].repo,
                            "amount": amount,
                        }
                    )
        return sorted(changes, key=lambda change: (-change["amount"], change["repo"]))


def load_history(db: Session, account_id: int, since: datetime | None) -> History:
    followers = (
        select(FollowerEvent)
        .where(FollowerEvent.github_account_id == account_id)
        .order_by(FollowerEvent.detected_at, FollowerEvent.id)
    )
    repo_events = (
        select(RepoEvent.type, RepoEvent.amount, RepoEvent.happened_at, Repo.id, Repo.name)
        .join(Repo, Repo.id == RepoEvent.repo_id)
        .where(Repo.github_account_id == account_id)
    )
    if since is not None:
        followers = followers.where(FollowerEvent.detected_at > since - REFOLLOW_WITHIN)
        repo_events = repo_events.where(RepoEvent.happened_at > since)

    people: dict[int | str, list[PersonEvent]] = defaultdict(list)
    totals = []
    for event in db.scalars(followers):
        if event.actor_login is None:
            totals.append(CountEvent(event.type, event.amount, event.detected_at))
        else:
            person = event.actor_github_id or event.actor_login
            people[person].append(PersonEvent(event.type, event.actor_login, event.detected_at))
    return History(
        people=list(people.values()),
        totals=totals,
        repos=[RepoChange(*row) for row in db.execute(repo_events)],
    )


def describe(change: Change) -> str:
    amount = change["amount"]
    if change["type"] in ("follow", "unfollow"):
        return f"{_names(change['logins'], amount)} {change['type']}ed you"
    thing = "fork" if change["type"] == "fork" else "star"
    things = thing if amount == 1 else f"{thing}s"
    if change["type"] == "unstar":
        return f"{change['repo']} lost {amount} {things}"
    return f"{change['repo']} got {amount} new {things}"


def _new_follower(events: Sequence[PersonEvent], since: datetime) -> PersonEvent | None:
    recent = [event for event in events if event.at > since]
    if not recent or recent[0].type != "follow" or recent[-1].type != "follow":
        return None
    first = recent[0]
    came_back = any(
        event.type == "unfollow" and first.at - REFOLLOW_WITHIN <= event.at < first.at
        for event in events
        if event not in recent
    )
    return None if came_back else first


def _lost_follower(
    events: Sequence[PersonEvent],
    since: datetime,
    until: datetime,
    reported_at: Sequence[datetime],
) -> PersonEvent | None:
    if not events or events[-1].type != "unfollow":
        return None
    last = events[-1]
    if not since < last.at + UNFOLLOW_DELAY <= until:
        return None
    came = events[-2] if len(events) > 1 and events[-2].type == "follow" else None
    if came and any(came.at < at <= last.at for at in reported_at):
        return last
    # Someone who came and left on the same day was never shown as a new follower.
    return None if came and came.at.date() == last.at.date() else last


def _difference(events: Iterable[CountEvent], plus: str) -> int:
    return sum(event.amount if event.type == plus else -event.amount for event in events)


def _people_change(kind: str, people: list[PersonEvent], unnamed: int) -> list[Change]:
    amount = len(people) + unnamed
    if amount == 0:
        return []
    people.sort(key=lambda person: (person.at, person.login))
    logins = [person.login for person in people[:NAMES_SHOWN]]
    return [{"type": kind, "logins": logins, "amount": amount}]


def _names(logins: Sequence[str], amount: int) -> str:
    others = amount - len(logins)
    if not logins:
        return "1 person" if amount == 1 else f"{amount} people"
    parts = list(logins)
    if others:
        parts.append("1 other" if others == 1 else f"{others} others")
    return parts[0] if len(parts) == 1 else f"{', '.join(parts[:-1])} and {parts[-1]}"

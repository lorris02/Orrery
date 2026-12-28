import datetime as dt
from datetime import datetime
from typing import Any

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
    false,
    func,
    text,
    true,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("theme IN ('light', 'dark', 'system')", name="theme"),
        CheckConstraint("accent IN ('apricot', 'blue', 'violet', 'graphite')", name="accent"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    password_hash: Mapped[str | None] = mapped_column(String(255))
    google_id: Mapped[str | None] = mapped_column(String(255), unique=True)
    email_verified: Mapped[bool] = mapped_column(default=False, server_default=false())
    totp_secret: Mapped[str | None] = mapped_column(String(255))
    theme: Mapped[str] = mapped_column(String(10), default="system", server_default="system")
    accent: Mapped[str] = mapped_column(String(10), default="apricot", server_default="apricot")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class AuthToken(Base):
    __tablename__ = "auth_tokens"
    __table_args__ = (
        CheckConstraint("type IN ('verify', 'login', 'reset', 'email')", name="type"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    type: Mapped[str] = mapped_column(String(10))
    token_hash: Mapped[str] = mapped_column(String(64))
    # The address an email change is for.
    new_email: Mapped[str | None] = mapped_column(String(320))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class LoginSession(Base):
    __tablename__ = "login_sessions"

    id_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class GithubAccount(Base):
    __tablename__ = "github_accounts"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    github_user_id: Mapped[int] = mapped_column(BigInteger, unique=True)
    username: Mapped[str] = mapped_column(String(255))
    access_token: Mapped[str] = mapped_column(Text)
    refresh_token: Mapped[str | None] = mapped_column(Text)
    token_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Empty while the GitHub App isn't installed on this account.
    installation_id: Mapped[int | None] = mapped_column(BigInteger)
    # When traffic was last read for every repo. Empty again after a new install.
    traffic_read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    access_lost_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Empty while no follower names are saved: before the first read, or with only a total.
    followers_read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    name: Mapped[str | None] = mapped_column(Text)
    bio: Mapped[str | None] = mapped_column(Text)
    location: Mapped[str | None] = mapped_column(Text)
    company: Mapped[str | None] = mapped_column(Text)
    website: Mapped[str | None] = mapped_column(Text)
    github_created_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    following: Mapped[int | None]
    public_repos: Mapped[int | None]
    checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Repo(Base):
    __tablename__ = "repos"
    # Per account, because a repo can move to another user, who starts with an empty history.
    __table_args__ = (UniqueConstraint("github_account_id", "github_repo_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    github_account_id: Mapped[int] = mapped_column(
        ForeignKey("github_accounts.id", ondelete="CASCADE"), index=True
    )
    github_repo_id: Mapped[int] = mapped_column(BigInteger)
    name: Mapped[str] = mapped_column(String(255))
    description: Mapped[str | None] = mapped_column(Text)
    language: Mapped[str | None] = mapped_column(String(100))
    stars: Mapped[int]
    forks: Mapped[int]
    readme_html: Mapped[str | None] = mapped_column(Text)
    pushed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    synced_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    added_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    traffic_saved_on: Mapped[dt.date | None] = mapped_column(Date)
    # False once the repo is private, deleted or moved away. Its history stays.
    is_listed: Mapped[bool] = mapped_column(default=True, server_default=true())

    account: Mapped[GithubAccount] = relationship()

    @property
    def url(self) -> str:
        return f"https://github.com/{self.account.username}/{self.name}"


class RepoEvent(Base):
    __tablename__ = "repo_events"
    __table_args__ = (CheckConstraint("type IN ('star', 'unstar', 'fork')", name="type"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    repo_id: Mapped[int] = mapped_column(ForeignKey("repos.id", ondelete="CASCADE"), index=True)
    type: Mapped[str] = mapped_column(String(10))
    actor_login: Mapped[str | None] = mapped_column(String(255))
    amount: Mapped[int] = mapped_column(default=1, server_default="1")
    happened_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class FollowerEvent(Base):
    __tablename__ = "follower_events"
    __table_args__ = (CheckConstraint("type IN ('follow', 'unfollow')", name="type"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    github_account_id: Mapped[int] = mapped_column(
        ForeignKey("github_accounts.id", ondelete="CASCADE"), index=True
    )
    type: Mapped[str] = mapped_column(String(10))
    # Both empty when only the number of followers is tracked.
    actor_login: Mapped[str | None] = mapped_column(String(255))
    actor_github_id: Mapped[int | None] = mapped_column(BigInteger)
    amount: Mapped[int] = mapped_column(default=1, server_default="1")
    detected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class CurrentFollower(Base):
    __tablename__ = "current_followers"
    __table_args__ = (
        Index(
            "uq_current_followers_github_id",
            "github_account_id",
            "follower_github_id",
            unique=True,
        ),
    )

    github_account_id: Mapped[int] = mapped_column(
        ForeignKey("github_accounts.id", ondelete="CASCADE"), primary_key=True
    )
    follower_login: Mapped[str] = mapped_column(String(255), primary_key=True)
    follower_github_id: Mapped[int | None] = mapped_column(BigInteger)
    first_seen: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    missing_since: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class FollowerCount(Base):
    __tablename__ = "follower_counts"

    github_account_id: Mapped[int] = mapped_column(
        ForeignKey("github_accounts.id", ondelete="CASCADE"), primary_key=True
    )
    date: Mapped[dt.date] = mapped_column(Date, primary_key=True)
    count: Mapped[int]


class TrafficDaily(Base):
    __tablename__ = "traffic_daily"

    repo_id: Mapped[int] = mapped_column(
        ForeignKey("repos.id", ondelete="CASCADE"), primary_key=True
    )
    date: Mapped[dt.date] = mapped_column(Date, primary_key=True)
    views: Mapped[int]
    unique_views: Mapped[int]
    clones: Mapped[int]
    unique_clones: Mapped[int]


class TrafficReferrer(Base):
    __tablename__ = "traffic_referrers"

    repo_id: Mapped[int] = mapped_column(
        ForeignKey("repos.id", ondelete="CASCADE"), primary_key=True
    )
    date: Mapped[dt.date] = mapped_column(Date, primary_key=True)
    referrer: Mapped[str] = mapped_column(String(255), primary_key=True)
    count: Mapped[int]
    uniques: Mapped[int]


class Notification(Base):
    __tablename__ = "notifications"
    __table_args__ = (
        CheckConstraint(
            "type IN ('follow', 'unfollow', 'star', 'unstar', 'fork', 'summary', 'more')",
            name="type",
        ),
        Index("ix_notifications_user_id_created_at", "user_id", "created_at"),
        Index("uq_notifications_group_key", "user_id", "group_key", unique=True),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    type: Mapped[str] = mapped_column(String(20))
    data: Mapped[dict[str, Any]] = mapped_column(JSONB)
    # The day, type and repo it is about, so later changes update the same row.
    group_key: Mapped[str | None] = mapped_column(String(100))
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    emailed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class NotificationSettings(Base):
    __tablename__ = "notification_settings"
    __table_args__ = (
        CheckConstraint("in_app_mode IN ('instant', 'daily')", name="in_app_mode"),
        CheckConstraint("email_mode IN ('instant', 'daily')", name="email_mode"),
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    new_followers: Mapped[bool] = mapped_column(server_default="true")
    lost_followers: Mapped[bool] = mapped_column(server_default="true")
    new_stars: Mapped[bool] = mapped_column(server_default="true")
    lost_stars: Mapped[bool] = mapped_column(server_default="true")
    new_forks: Mapped[bool] = mapped_column(server_default="true")
    email_enabled: Mapped[bool] = mapped_column(server_default="true")
    in_app_mode: Mapped[str] = mapped_column(String(10), server_default="instant")
    summary_from: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    email_mode: Mapped[str] = mapped_column(String(10), server_default="daily")
    email_from: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # The address the mail server refused. Emails pause while the user still has it.
    refused_address: Mapped[str | None] = mapped_column(String(320))


class Email(Base):
    __tablename__ = "emails"
    __table_args__ = (
        CheckConstraint("kind IN ('code', 'alert', 'weekly', 'notice')", name="kind"),
        CheckConstraint("state IN ('waiting', 'sent', 'failed')", name="state"),
        Index("ix_emails_waiting", "next_try_at", postgresql_where=text("state = 'waiting'")),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(10))
    # Empty for the user's own address, which is looked up when the email is sent.
    to_address: Mapped[str | None] = mapped_column(String(320))
    subject: Mapped[str] = mapped_column(String(255))
    body: Mapped[str | None] = mapped_column(Text)
    covers_from: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    state: Mapped[str] = mapped_column(String(10), default="waiting", server_default="waiting")
    attempts: Mapped[int] = mapped_column(default=0, server_default="0")
    next_try_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)


class ScheduledWork(Base):
    __tablename__ = "scheduled_work"
    __table_args__ = (
        CheckConstraint("kind IN ('check', 'traffic', 'digest', 'weekly')", name="kind"),
    )

    github_account_id: Mapped[int] = mapped_column(
        ForeignKey("github_accounts.id", ondelete="CASCADE"), primary_key=True
    )
    kind: Mapped[str] = mapped_column(String(10), primary_key=True)
    due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    failures: Mapped[int] = mapped_column(default=0, server_default="0")

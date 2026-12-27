import datetime as dt
from datetime import datetime
from typing import Annotated, Literal

from fastapi import Path
from pydantic import (
    AfterValidator,
    AwareDatetime,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    SecretStr,
)


def _refuse_encoded(email: str) -> str:
    # Email software decodes this, so the message would go to another address or crash.
    if "=?" in email:
        raise ValueError("This email address can't be used")
    return email


LowercaseEmail = Annotated[EmailStr, AfterValidator(_refuse_encoded), AfterValidator(str.lower)]


def _refuse_half_characters(password: SecretStr) -> SecretStr:
    # JSON can carry half of a character pair, which can't be hashed.
    try:
        password.get_secret_value().encode()
    except UnicodeEncodeError:
        raise ValueError("This password can't be used") from None
    return password


Password = Annotated[SecretStr, Field(max_length=128), AfterValidator(_refuse_half_characters)]
NewPassword = Annotated[
    SecretStr, Field(min_length=12, max_length=128), AfterValidator(_refuse_half_characters)
]
# The highest number the id columns can hold.
RowId = Annotated[int, Path(ge=1, le=2**31 - 1)]
AlertType = Literal["follow", "unfollow", "star", "unstar", "fork"]
AlertMode = Literal["instant", "daily"]
Theme = Literal["light", "dark", "system"]
Accent = Literal["apricot", "blue", "violet", "graphite"]
Code = Annotated[str, Field(pattern=r"^[0-9]{6}$")]


class SignupRequest(BaseModel):
    email: LowercaseEmail
    password: NewPassword


class VerifyEmailRequest(BaseModel):
    email: LowercaseEmail
    code: Code


class ResendCodeRequest(BaseModel):
    email: LowercaseEmail


class PasswordResetRequest(BaseModel):
    email: LowercaseEmail


class PasswordResetConfirm(BaseModel):
    email: LowercaseEmail
    code: Code
    password: NewPassword


class LoginRequest(BaseModel):
    email: LowercaseEmail
    password: Password


class DeleteAccountRequest(BaseModel):
    password: Password


class ChangePasswordRequest(BaseModel):
    current_password: Password
    new_password: NewPassword


class ChangeEmailRequest(BaseModel):
    email: LowercaseEmail
    password: Password


class ConfirmEmailRequest(BaseModel):
    code: Code


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    email_verified: bool
    theme: Theme
    accent: Accent
    created_at: datetime


class AppearanceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    theme: Theme
    accent: Accent


class AppearanceUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    theme: Theme | None = None
    accent: Accent | None = None


class GithubConnectionOut(BaseModel):
    username: str | None = None
    avatar_url: str | None = None
    name: str | None = None
    bio: str | None = None
    location: str | None = None
    company: str | None = None
    website: str | None = None
    github_created_at: datetime | None = None
    followers: int | None = None
    following: int | None = None
    public_repos: int | None = None
    checked_at: datetime | None = None
    next_check_at: datetime | None = None
    next_traffic_at: datetime | None = None
    # When the charts with one number a day get their next one.
    next_day_at: datetime | None = None
    first_fetch: bool = False
    # Empty until the first check has asked GitHub.
    app_installed: bool | None = None
    needs_reconnect: bool = False
    follower_tracking: Literal["hourly", "daily", "count"] = "hourly"


class SavedOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    username: str
    repos: int
    days: int
    # Days of traffic that GitHub itself has already deleted.
    days_only_here: int
    first_day: dt.date | None
    changes: int


class RepoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str | None
    language: str | None
    stars: int
    forks: int
    pushed_at: datetime | None
    synced_at: datetime


class RepoListItem(RepoOut):
    # One number for each of the last 30 days, or None for a day that was not saved.
    daily_views: list[int | None] = []


class RepoDetailOut(RepoOut):
    url: str
    # Saved as an empty text when the repo has none.
    readme_html: Annotated[str | None, AfterValidator(lambda text: text or None)]


class RepoListOut(BaseModel):
    import_status: Literal["idle", "running", "failed"]
    repos: list[RepoListItem]


class RefreshOut(BaseModel):
    status: Literal["idle", "running", "failed"]
    # How many of each change the last finished refresh found.
    changes: dict[AlertType, int] | None


class NotificationData(BaseModel):
    logins: list[str] = []
    repo_id: int | None = None
    repo: str | None = None
    amount: int


class SummaryChange(NotificationData):
    type: AlertType


class SummaryData(BaseModel):
    changes: list[SummaryChange]


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    type: AlertType | Literal["summary", "more"]
    data: SummaryData | NotificationData
    avatars: dict[str, str] = {}
    read_at: datetime | None
    created_at: datetime


class NotificationUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    read: bool = True


class MarkedRead(BaseModel):
    model_config = ConfigDict(extra="forbid")

    read_at: AwareDatetime
    count: int = 0


class NotificationListOut(BaseModel):
    unread_count: int
    has_more: bool
    notifications: list[NotificationOut]


class NotificationSettingsOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    new_followers: bool
    lost_followers: bool
    new_stars: bool
    lost_stars: bool
    new_forks: bool
    email_enabled: bool
    email_refused: bool
    email_mode: AlertMode
    in_app_mode: AlertMode


class NotificationSettingsUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    new_followers: bool | None = None
    lost_followers: bool | None = None
    new_stars: bool | None = None
    lost_stars: bool | None = None
    new_forks: bool | None = None
    email_enabled: bool | None = None
    email_mode: AlertMode | None = None
    in_app_mode: AlertMode | None = None


class DayCount(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    date: dt.date
    count: int


class TrafficDayOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    date: dt.date
    views: int
    unique_views: int
    clones: int
    unique_clones: int


class ReferrerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    referrer: str
    count: int
    uniques: int


class TrafficOut(BaseModel):
    days: list[TrafficDayOut]
    referrers: list[ReferrerOut]


class DashboardTraffic(BaseModel):
    date: dt.date
    views: int
    clones: int


class RepoTraffic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    views: int
    clones: int


class DayTrafficOut(BaseModel):
    date: dt.date
    repos: list[RepoTraffic]


class DashboardOut(BaseModel):
    connected: bool
    needs_reconnect: bool = False
    followers: int | None = None
    followers_change: int = 0
    repos: int = 0
    stars: int = 0
    stars_change: int = 0
    forks: int = 0
    views: int = 0
    clones: int = 0
    updated_at: datetime | None = None
    traffic: list[DashboardTraffic] = []

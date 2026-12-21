from datetime import datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field, SecretStr

LowercaseEmail = Annotated[EmailStr, AfterValidator(str.lower)]
NewPassword = Annotated[SecretStr, Field(min_length=8, max_length=128)]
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
    password: SecretStr = Field(max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    email_verified: bool
    created_at: datetime


class GithubConnectionOut(BaseModel):
    username: str | None


class RepoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str | None
    language: str | None
    stars: int
    forks: int
    synced_at: datetime


class RepoDetailOut(RepoOut):
    url: str
    readme_html: str | None


class RepoListOut(BaseModel):
    import_status: Literal["idle", "running", "failed"]
    repos: list[RepoOut]


class NotificationData(BaseModel):
    login: str | None = None
    repo_id: int | None = None
    repo: str | None = None
    amount: int | None = None


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    type: Literal["follow", "unfollow", "star", "unstar", "fork"]
    data: NotificationData
    read_at: datetime | None
    created_at: datetime


class NotificationListOut(BaseModel):
    unread_count: int
    has_more: bool
    notifications: list[NotificationOut]

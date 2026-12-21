from datetime import datetime
from typing import Annotated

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

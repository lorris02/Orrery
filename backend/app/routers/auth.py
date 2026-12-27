from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Cookie, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.config import settings
from app.deps import CurrentUser, DbSession, Visitor
from app.jobs import send_codes
from app.models import User
from app.routers.errors import too_many_attempts
from app.schemas import (
    LoginRequest,
    PasswordResetConfirm,
    PasswordResetRequest,
    ResendCodeRequest,
    SignupRequest,
    UserOut,
    VerifyEmailRequest,
)
from app.services import auth, sessions
from app.services.errors import TooManyAttemptsError
from app.visitors import HOUR, limit_visitor

router = APIRouter(prefix="/auth", tags=["auth"])

COOKIE_NAME = "access_token"


def invalid_code() -> HTTPException:
    return HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid or expired code")


def email_not_sent() -> HTTPException:
    return HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "The email could not be sent")


def email_taken() -> HTTPException:
    return HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists")


def set_login_cookie(response: Response, db: Session, user: User) -> None:
    response.set_cookie(
        COOKIE_NAME,
        sessions.start(db, user),
        max_age=int(sessions.LIFETIME.total_seconds()),
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
    )


@router.post(
    "/signup",
    status_code=status.HTTP_201_CREATED,
    response_model=UserOut,
    dependencies=[Depends(limit_visitor("signup", 5, HOUR))],
)
def signup(body: SignupRequest, db: DbSession, background: BackgroundTasks) -> User:
    try:
        user = auth.sign_up(db, body.email, body.password.get_secret_value())
    except auth.EmailTakenError:
        raise email_taken() from None
    except auth.EmailNotSentError:
        raise email_not_sent() from None
    background.add_task(send_codes)
    return user


@router.post(
    "/verify-email",
    response_model=UserOut,
    dependencies=[Depends(limit_visitor("code", 30))],
)
def verify_email(body: VerifyEmailRequest, db: DbSession, visitor: Visitor) -> User:
    try:
        return auth.verify_email(db, body.email, body.code, visitor)
    except auth.InvalidCodeError:
        raise invalid_code() from None
    except TooManyAttemptsError:
        raise too_many_attempts() from None


@router.post(
    "/resend-code",
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(limit_visitor("resend", 10, HOUR))],
)
def resend_code(body: ResendCodeRequest, db: DbSession, background: BackgroundTasks) -> None:
    try:
        auth.resend_verify_code(db, body.email)
    except auth.EmailNotSentError:
        raise email_not_sent() from None
    except TooManyAttemptsError:
        raise too_many_attempts() from None
    background.add_task(send_codes)


@router.post(
    "/login",
    response_model=UserOut,
    dependencies=[Depends(limit_visitor("login", 30))],
)
def login(body: LoginRequest, response: Response, db: DbSession, visitor: Visitor) -> User:
    try:
        user = auth.log_in(db, body.email, body.password.get_secret_value(), visitor)
    except auth.InvalidLoginError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Wrong email or password") from None
    except auth.EmailNotVerifiedError:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Confirm your email first") from None
    except TooManyAttemptsError:
        raise too_many_attempts() from None
    set_login_cookie(response, db, user)
    return user


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    response: Response, db: DbSession, access_token: Annotated[str | None, Cookie()] = None
) -> None:
    if access_token:
        sessions.end(db, access_token)
    clear_login_cookie(response)


def clear_login_cookie(response: Response) -> None:
    response.delete_cookie(
        COOKIE_NAME, httponly=True, secure=settings.cookie_secure, samesite="lax"
    )


@router.get("/me", response_model=UserOut)
def me(user: CurrentUser) -> User:
    return user


@router.post(
    "/password-reset",
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(limit_visitor("reset", 5, HOUR))],
)
def request_password_reset(
    body: PasswordResetRequest, db: DbSession, background: BackgroundTasks
) -> None:
    try:
        auth.request_password_reset(db, body.email)
    except auth.EmailNotSentError:
        raise email_not_sent() from None
    except TooManyAttemptsError:
        raise too_many_attempts() from None
    background.add_task(send_codes)


@router.post(
    "/password-reset/confirm",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(limit_visitor("code", 30))],
)
def confirm_password_reset(body: PasswordResetConfirm, db: DbSession, visitor: Visitor) -> None:
    try:
        auth.reset_password(db, body.email, body.code, body.password.get_secret_value(), visitor)
    except auth.InvalidCodeError:
        raise invalid_code() from None
    except TooManyAttemptsError:
        raise too_many_attempts() from None

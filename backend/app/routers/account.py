from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Response, status

from app.deps import CurrentUser, DbSession, Visitor
from app.jobs import send_codes, send_notices
from app.models import User
from app.routers.auth import (
    clear_login_cookie,
    email_not_sent,
    email_taken,
    invalid_code,
    set_login_cookie,
)
from app.routers.errors import too_many_attempts
from app.schemas import (
    ChangeEmailRequest,
    ChangePasswordRequest,
    ConfirmEmailRequest,
    DeleteAccountRequest,
    UserOut,
)
from app.services import account, auth, repos
from app.services.errors import TooManyAttemptsError, WrongPasswordError
from app.visitors import HOUR, limit_visitor

router = APIRouter(prefix="/account", tags=["account"])


def wrong_password() -> HTTPException:
    return HTTPException(status.HTTP_403_FORBIDDEN, "Wrong password")


@router.post(
    "/email",
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(limit_visitor("resend", 10, HOUR))],
)
def request_email_change(
    body: ChangeEmailRequest,
    user: CurrentUser,
    db: DbSession,
    visitor: Visitor,
    background: BackgroundTasks,
) -> None:
    try:
        auth.request_email_change(db, user, body.email, body.password.get_secret_value(), visitor)
    except WrongPasswordError:
        raise wrong_password() from None
    except auth.EmailTakenError:
        raise email_taken() from None
    except auth.EmailNotSentError:
        raise email_not_sent() from None
    except TooManyAttemptsError:
        raise too_many_attempts() from None
    background.add_task(send_codes)


@router.post(
    "/email/confirm",
    response_model=UserOut,
    dependencies=[Depends(limit_visitor("code", 30))],
)
def confirm_email_change(
    body: ConfirmEmailRequest,
    response: Response,
    user: CurrentUser,
    db: DbSession,
    background: BackgroundTasks,
) -> User:
    try:
        auth.confirm_email_change(db, user, body.code)
    except auth.InvalidCodeError:
        raise invalid_code() from None
    except auth.EmailTakenError:
        raise email_taken() from None
    except TooManyAttemptsError:
        raise too_many_attempts() from None
    background.add_task(send_notices)
    # The change ended every session, so this browser gets a new one.
    set_login_cookie(response, db, user)
    return user


@router.post("/password", status_code=status.HTTP_204_NO_CONTENT)
def change_password(
    body: ChangePasswordRequest,
    response: Response,
    user: CurrentUser,
    db: DbSession,
    visitor: Visitor,
) -> None:
    try:
        auth.change_password(
            db,
            user,
            body.current_password.get_secret_value(),
            body.new_password.get_secret_value(),
            visitor,
        )
    except WrongPasswordError:
        raise wrong_password() from None
    except TooManyAttemptsError:
        raise too_many_attempts() from None
    # The change ended every session, so this browser gets a new one.
    set_login_cookie(response, db, user)


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
def delete_account(
    body: DeleteAccountRequest,
    response: Response,
    user: CurrentUser,
    db: DbSession,
    visitor: Visitor,
) -> None:
    try:
        account.delete_account(db, user, body.password.get_secret_value(), visitor)
    except WrongPasswordError:
        raise wrong_password() from None
    except TooManyAttemptsError:
        raise too_many_attempts() from None
    repos.clear_import_status(user)
    clear_login_cookie(response)

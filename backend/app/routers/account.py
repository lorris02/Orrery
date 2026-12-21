from fastapi import APIRouter, HTTPException, Response, status

from app.deps import CurrentUser, DbSession
from app.routers.auth import logout
from app.routers.errors import too_many_attempts
from app.schemas import DeleteAccountRequest
from app.services import account, repos
from app.services.errors import TooManyAttemptsError

router = APIRouter(prefix="/account", tags=["account"])


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
def delete_account(
    body: DeleteAccountRequest, response: Response, user: CurrentUser, db: DbSession
) -> None:
    try:
        account.delete_account(db, user, body.password.get_secret_value())
    except account.WrongPasswordError:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Wrong password") from None
    except TooManyAttemptsError:
        raise too_many_attempts() from None
    repos.clear_import_status(user)
    logout(response)

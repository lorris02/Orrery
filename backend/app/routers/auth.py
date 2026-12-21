from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import User
from app.schemas import SignupRequest, UserOut, VerifyEmailRequest
from app.services import auth

router = APIRouter(prefix="/auth", tags=["auth"])

DbSession = Annotated[Session, Depends(get_db)]


@router.post("/signup", status_code=status.HTTP_201_CREATED, response_model=UserOut)
def signup(body: SignupRequest, db: DbSession) -> User:
    try:
        return auth.sign_up(db, body.email, body.password.get_secret_value())
    except auth.EmailTakenError:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "An account with this email already exists"
        ) from None
    except auth.EmailNotSentError:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "The confirmation email could not be sent"
        ) from None


@router.post("/verify-email", response_model=UserOut)
def verify_email(body: VerifyEmailRequest, db: DbSession) -> User:
    try:
        return auth.verify_email(db, body.email, body.code)
    except auth.InvalidCodeError:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid or expired code") from None
    except auth.TooManyAttemptsError:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS, "Too many attempts, try again in 15 minutes"
        ) from None

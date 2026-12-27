from typing import Annotated

from fastapi import Cookie, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import User
from app.services import sessions
from app.visitors import visitor_address

# Closed before background work starts, so that work can't use up every connection.
DbSession = Annotated[Session, Depends(get_db, scope="function")]


def get_optional_user(
    db: DbSession, access_token: Annotated[str | None, Cookie()] = None
) -> User | None:
    return sessions.find_user(db, access_token) if access_token else None


OptionalUser = Annotated[User | None, Depends(get_optional_user)]


def get_current_user(user: OptionalUser) -> User:
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not logged in")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
Visitor = Annotated[str | None, Depends(visitor_address)]

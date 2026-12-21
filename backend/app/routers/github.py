from contextlib import suppress

from fastapi import APIRouter, BackgroundTasks, status
from fastapi.responses import RedirectResponse
from kombu.exceptions import OperationalError

from app.config import settings
from app.deps import CurrentUser, DbSession, OptionalUser
from app.jobs import queue_due_work
from app.schemas import GithubConnectionOut
from app.services import github, repos, work
from app.services.checks import follower_tracking, last_follower_count

router = APIRouter(prefix="/github", tags=["github"])


def redirect(url: str) -> RedirectResponse:
    return RedirectResponse(url, status.HTTP_303_SEE_OTHER)


def back_to_settings(result: str) -> RedirectResponse:
    return redirect(f"{settings.frontend_url}/settings?github={result}")


@router.get("")
def connection(user: CurrentUser, db: DbSession) -> GithubConnectionOut:
    account = github.get_account(db, user)
    if account is None:
        return GithubConnectionOut()
    followers = last_follower_count(db, account.id)
    return GithubConnectionOut(
        username=account.username,
        avatar_url=github.avatar_url(account.github_user_id),
        name=account.name,
        bio=account.bio,
        location=account.location,
        company=account.company,
        website=account.website,
        github_created_at=account.github_created_at,
        followers=followers,
        following=account.following,
        public_repos=account.public_repos,
        checked_at=account.checked_at,
        next_check_at=work.next_check(db, account),
        needs_reconnect=account.access_lost_at is not None,
        follower_tracking=follower_tracking(followers or 0),
    )


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
def disconnect(user: CurrentUser, db: DbSession) -> None:
    github.disconnect(db, user)
    repos.clear_import_status(user)


@router.get("/connect")
def connect(user: CurrentUser) -> RedirectResponse:
    return redirect(github.start_connection(user))


@router.get("/callback")
def callback(
    user: OptionalUser,
    db: DbSession,
    background: BackgroundTasks,
    state: str = "",
    code: str = "",
    error: str = "",
) -> RedirectResponse:
    if user is None:
        return redirect(f"{settings.frontend_url}/login")
    if not github.use_state(user, state):
        return back_to_settings("failed")
    if error == "access_denied":
        return back_to_settings("cancelled")
    try:
        account = github.finish_connection(db, user, code)
    except github.GithubError:
        return back_to_settings("failed")
    except github.GithubAccountTakenError:
        return back_to_settings("taken")
    except github.GithubAccountChangedError:
        return back_to_settings("different")
    work.schedule_account(db, account.id)
    db.commit()
    repos.start_import(user, account, background)
    with suppress(OperationalError):
        # If the queue is down, the next hourly start does it.
        queue_due_work(work.FIRST_CHECK_AFTER.total_seconds() + 1)
    return back_to_settings("connected")

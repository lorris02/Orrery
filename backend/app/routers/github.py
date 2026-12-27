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
from app.services.errors import TooManyAttemptsError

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
        next_check_at=work.next_run(db, account, "check"),
        next_traffic_at=work.next_run(db, account, "traffic"),
        next_day_at=work.next_day(account),
        first_fetch=work.first_fetch_is_running(db, account, followers),
        app_installed=None if followers is None else account.installation_id is not None,
        needs_reconnect=account.access_lost_at is not None,
        follower_tracking=follower_tracking(followers or 0),
    )


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
def disconnect(user: CurrentUser, db: DbSession) -> None:
    github.disconnect(db, user)
    repos.clear_import_status(user)


def ask_to_log_in() -> RedirectResponse:
    """A browser follows these links itself. The site asks for the login, then comes back here."""
    return redirect(f"{settings.frontend_url}/settings/github")


@router.get("/connect")
def connect(user: OptionalUser) -> RedirectResponse:
    if user is None:
        return ask_to_log_in()
    return redirect(github.start_connection(user))


@router.get("/install")
def install(user: OptionalUser) -> RedirectResponse:
    if user is None:
        return ask_to_log_in()
    if not settings.github_app_slug:
        return back_to_settings("failed")
    return redirect(github.INSTALL_URL.format(settings.github_app_slug))


@router.get("/installed")
def installed(user: OptionalUser, db: DbSession, background: BackgroundTasks) -> RedirectResponse:
    """GitHub sends people here after an install. A check then finds out what was installed."""
    if user is None:
        return redirect(f"{settings.frontend_url}/login")
    with suppress(repos.NotConnectedError, repos.ImportRunningError, TooManyAttemptsError):
        repos.request_import(db, user, background)
    return redirect(f"{settings.frontend_url}/")


@router.get("/callback")
def callback(
    user: OptionalUser,
    db: DbSession,
    background: BackgroundTasks,
    state: str = "",
    code: str = "",
    error: str = "",
    installation_id: str = "",
) -> RedirectResponse:
    if installation_id and not state:
        # An install that starts on GitHub has no state, so its code can't be trusted.
        return installed(user, db, background)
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
    return redirect(f"{settings.frontend_url}/?github=connected")

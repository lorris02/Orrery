from fastapi import APIRouter, BackgroundTasks, HTTPException, status

from app.deps import CurrentUser, DbSession
from app.models import Repo
from app.routers.errors import too_many_attempts
from app.schemas import RefreshOut, RepoDetailOut, RepoListOut, RowId
from app.services import repos
from app.services.errors import TooManyAttemptsError

router = APIRouter(prefix="/repos", tags=["repos"])


@router.get("")
def list_repos(user: CurrentUser, db: DbSession) -> RepoListOut:
    return RepoListOut(
        import_status=repos.get_import_status(user),
        repos=repos.list_repos(db, user),
    )


@router.post("/import", status_code=status.HTTP_202_ACCEPTED)
def import_repos(user: CurrentUser, db: DbSession, background: BackgroundTasks) -> None:
    try:
        repos.request_import(db, user, background)
    except repos.NotConnectedError:
        raise HTTPException(status.HTTP_409_CONFLICT, "Connect GitHub first") from None
    except repos.ImportRunningError:
        raise HTTPException(status.HTTP_409_CONFLICT, "An import is already running") from None
    except TooManyAttemptsError:
        raise too_many_attempts() from None


@router.get("/import")
def get_import(user: CurrentUser) -> RefreshOut:
    return RefreshOut.model_validate(
        {"status": repos.get_import_status(user), "changes": repos.get_import_changes(user)}
    )


@router.get("/{repo_id}", response_model=RepoDetailOut)
def get_repo(repo_id: RowId, user: CurrentUser, db: DbSession) -> Repo:
    repo = repos.get_repo(db, user, repo_id)
    if repo is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Repo not found")
    return repo

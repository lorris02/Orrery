import secrets
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, status
from kombu.exceptions import OperationalError

from app import jobs
from app.config import settings

router = APIRouter(tags=["jobs"])


def check_cron_secret(x_cron_secret: Annotated[str, Header()] = "") -> None:
    expected = settings.cron_secret.get_secret_value()
    if not expected or not secrets.compare_digest(x_cron_secret.encode(), expected.encode()):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Wrong secret")


@router.post(
    "/jobs/run",
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(check_cron_secret)],
)
def run_due_work() -> None:
    try:
        jobs.queue_due_work()
    except OperationalError:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "The job queue is unavailable"
        ) from None


@router.head("/health/jobs", include_in_schema=False)
@router.get("/health/jobs")
def jobs_health() -> dict[str, str]:
    if not jobs.ran_recently():
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "No jobs have run in the last 3 hours"
        )
    return {"status": "ok"}


@router.post(
    "/jobs/backup-saved",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(check_cron_secret)],
)
def backup_saved() -> None:
    jobs.note_backup()


@router.head("/health/backup", include_in_schema=False)
@router.get("/health/backup")
def backup_health() -> dict[str, str]:
    if not jobs.backed_up_recently():
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "No backup was saved in the last 2 days"
        )
    return {"status": "ok"}

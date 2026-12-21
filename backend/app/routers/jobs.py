import secrets
from typing import Annotated

from fastapi import APIRouter, Header, HTTPException, status
from kombu.exceptions import OperationalError

from app import jobs
from app.config import settings

router = APIRouter(tags=["jobs"])


@router.post("/jobs/run", status_code=status.HTTP_202_ACCEPTED)
def run_due_work(x_cron_secret: Annotated[str, Header()] = "") -> None:
    expected = settings.cron_secret.get_secret_value()
    if not expected or not secrets.compare_digest(x_cron_secret.encode(), expected.encode()):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Wrong secret")
    try:
        jobs.queue_due_work()
    except OperationalError:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "The job queue is unavailable"
        ) from None


@router.get("/health/jobs")
def jobs_health() -> dict[str, str]:
    if not jobs.ran_recently():
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "No jobs have run in the last 3 hours"
        )
    return {"status": "ok"}

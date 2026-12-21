import secrets
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Header, HTTPException, status
from kombu.exceptions import OperationalError

from app import jobs
from app.config import settings

ScheduledJob = Literal["hourly-checks", "daily-traffic", "daily-summaries", "weekly-summaries"]
JOBS = {
    "hourly-checks": jobs.check_all_accounts,
    "daily-traffic": jobs.save_all_traffic,
    "daily-summaries": jobs.send_all_summaries,
    "weekly-summaries": jobs.send_all_weekly,
}


def check_secret(x_cron_secret: Annotated[str, Header()] = "") -> None:
    expected = settings.cron_secret.get_secret_value()
    if not expected or not secrets.compare_digest(x_cron_secret.encode(), expected.encode()):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Wrong secret")


router = APIRouter(prefix="/jobs", tags=["jobs"], dependencies=[Depends(check_secret)])


@router.post("/{name}", status_code=status.HTTP_202_ACCEPTED)
def start_job(name: ScheduledJob) -> None:
    try:
        JOBS[name].delay()
    except OperationalError:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "The job queue is unavailable"
        ) from None

import logging

from celery import Task
from kombu.exceptions import OperationalError

from app.celery_app import celery_app
from app.redis_client import redis_client
from app.services import emails, work

logger = logging.getLogger(__name__)

LAST_RUN_KEY = "jobs:last_run"
LAST_RUN_SECONDS = 3 * 60 * 60
# Work due later than this is left for the next hourly start.
WAIT_SECONDS = 15 * 60


class RetryingTask(Task):
    autoretry_for = (Exception,)
    max_retries = 3
    # Waits 10, 20 and 40 seconds, so a short outage passes before the last try.
    retry_backoff = 10
    retry_jitter = False


@celery_app.task(base=RetryingTask)
def heartbeat() -> None:
    logger.info("Background jobs are running")


@celery_app.task(base=RetryingTask)
def run_due_work() -> None:
    waits = [work.run_due(), emails.send_waiting()]
    redis_client.set(LAST_RUN_KEY, "1", ex=LAST_RUN_SECONDS)
    planned = [wait for wait in waits if wait is not None and wait <= WAIT_SECONDS]
    if planned:
        # Back of the queue, so one long list of work can't hold up everything else.
        queue_due_work(min(planned))


def queue_due_work(wait: float = 0) -> None:
    run_due_work.apply_async(countdown=wait or None)


def ran_recently() -> bool:
    return bool(redis_client.exists(LAST_RUN_KEY))


def send_codes() -> None:
    wait = emails.send_waiting("code")
    if wait is not None:
        try:
            queue_due_work(wait)
        except (OperationalError, OSError):
            logger.warning("The job queue is unavailable, so a code waits for the next run")

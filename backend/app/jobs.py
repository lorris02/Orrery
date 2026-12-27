import logging
from contextlib import suppress
from math import ceil
from time import time

from celery import Task
from kombu.exceptions import OperationalError
from redis.exceptions import RedisError

from app.celery_app import celery_app
from app.redis_client import redis_client
from app.services import emails, work

logger = logging.getLogger(__name__)

LAST_RUN_KEY = "jobs:last_run"
LAST_RUN_SECONDS = 3 * 60 * 60
PLANNED_KEY = "jobs:planned_run"
# After this long a run that never started is given up, so the next one can be added.
PLANNED_SPARE_SECONDS = 5 * 60
LAST_BACKUP_KEY = "jobs:last_backup"
# Two days and a bit, because GitHub starts the nightly backup at different times.
LAST_BACKUP_SECONDS = 50 * 60 * 60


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
    _forget_planned_run()
    waits = [work.run_due(), emails.send_waiting()]
    redis_client.set(LAST_RUN_KEY, "1", ex=LAST_RUN_SECONDS)
    planned = [wait for wait in waits if wait is not None and wait <= work.WAIT.total_seconds()]
    if planned:
        # Back of the queue, so one long list of work can't hold up everything else.
        queue_due_work(min(planned))


def queue_due_work(wait: float = 0) -> None:
    """Add a run, unless one is already planned by then. Otherwise every run could add another."""
    run_at = time() + wait
    try:
        planned = redis_client.get(PLANNED_KEY)
        if planned and float(planned) <= run_at + 1:
            return
        redis_client.set(PLANNED_KEY, run_at, ex=ceil(wait) + PLANNED_SPARE_SECONDS)
    except RedisError:
        logger.warning("The planned run could not be read")
    try:
        run_due_work.apply_async(countdown=wait or None)
    except Exception:
        with suppress(RedisError):
            redis_client.delete(PLANNED_KEY)
        raise


def _forget_planned_run() -> None:
    planned = redis_client.get(PLANNED_KEY)
    if planned and float(planned) <= time() + 1:
        redis_client.delete(PLANNED_KEY)


def ran_recently() -> bool:
    return bool(redis_client.exists(LAST_RUN_KEY))


def note_backup() -> None:
    redis_client.set(LAST_BACKUP_KEY, "1", ex=LAST_BACKUP_SECONDS)


def backed_up_recently() -> bool:
    return bool(redis_client.exists(LAST_BACKUP_KEY))


def send_codes() -> None:
    _send_at_once("code")


def send_notices() -> None:
    _send_at_once("notice")


def _send_at_once(kind: str) -> None:
    wait = emails.send_waiting(kind)
    if wait is not None:
        try:
            queue_due_work(wait)
        except (OperationalError, OSError):
            logger.warning("The job queue is unavailable, so a %s waits for the next run", kind)

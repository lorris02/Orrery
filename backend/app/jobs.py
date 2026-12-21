import logging

from celery import Task

from app.celery_app import celery_app
from app.mailer import send_email

logger = logging.getLogger(__name__)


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
def send_email_job(to: str, subject: str, body: str) -> None:
    send_email(to, subject, body)


def queue_email(to: str, subject: str, body: str) -> None:
    # Emails can hold login codes, and Celery logs a job's arguments unless told otherwise.
    send_email_job.apply_async(args=(to, subject, body), argsrepr="(hidden)")

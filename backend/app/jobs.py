import logging
from datetime import UTC, date, datetime

from celery import Task
from sqlalchemy import select

from app.celery_app import celery_app
from app.db import SessionLocal
from app.mailer import send_email
from app.models import GithubAccount, NotificationSettings
from app.services.alerts import send_summary
from app.services.checks import check_account
from app.services.github import GithubRateLimitError
from app.services.traffic import save_account_traffic
from app.services.weekly import send_weekly_summary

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


@celery_app.task(base=RetryingTask)
def check_all_accounts() -> None:
    with SessionLocal() as db:
        account_ids = db.scalars(select(GithubAccount.id)).all()
    for account_id in account_ids:
        check_account_job.delay(account_id)


@celery_app.task(base=RetryingTask)
def check_account_job(account_id: int) -> None:
    try:
        with SessionLocal() as db:
            check_account(db, account_id)
    except GithubRateLimitError:
        logger.warning("Check skipped for account %s: GitHub allowance is low", account_id)


@celery_app.task(base=RetryingTask)
def save_all_traffic() -> None:
    with SessionLocal() as db:
        account_ids = db.scalars(select(GithubAccount.id)).all()
    for account_id in account_ids:
        save_traffic_job.delay(account_id)


@celery_app.task(base=RetryingTask)
def save_traffic_job(account_id: int) -> None:
    try:
        with SessionLocal() as db:
            save_account_traffic(db, account_id)
    except GithubRateLimitError:
        logger.warning("Traffic skipped for account %s: GitHub allowance is low", account_id)


@celery_app.task(base=RetryingTask)
def send_all_summaries() -> None:
    with SessionLocal() as db:
        query = select(NotificationSettings.user_id).where(
            NotificationSettings.in_app_mode == "daily"
        )
        user_ids = db.scalars(query).all()
    for user_id in user_ids:
        send_summary_job.delay(user_id)


@celery_app.task(base=RetryingTask)
def send_summary_job(user_id: int) -> None:
    with SessionLocal() as db:
        send_summary(db, user_id)


@celery_app.task(base=RetryingTask)
def send_all_weekly() -> None:
    # Fixed here so a retry after midnight still covers the same week.
    today = datetime.now(UTC).date().isoformat()
    with SessionLocal() as db:
        account_ids = db.scalars(select(GithubAccount.id)).all()
    for account_id in account_ids:
        send_weekly_job.delay(account_id, today)


@celery_app.task(base=RetryingTask)
def send_weekly_job(account_id: int, today: str) -> None:
    with SessionLocal() as db:
        send_weekly_summary(db, account_id, date.fromisoformat(today))

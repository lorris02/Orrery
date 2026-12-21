from celery import Celery
from celery.schedules import crontab
from kombu.transport.redis import Transport

from app.config import settings

# The worker asks Redis for jobs again after this long. New jobs still arrive at once, and
# hosted Redis has a monthly command limit that the default of 1 second would use up.
Transport.brpop_timeout = 15

celery_app = Celery("github_tracker", broker=settings.redis_url, include=["app.jobs"])

celery_app.conf.update(
    task_ignore_result=True,
    # A job is only removed from the queue once it finishes, so a crashed worker doesn't lose it.
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    broker_connection_retry_on_startup=True,
    broker_connection_max_retries=None,
    task_publish_retry_policy={"max_retries": 1},
    timezone="UTC",
    beat_schedule={
        "heartbeat": {"task": "app.jobs.heartbeat", "schedule": 60.0},
        "hourly-checks": {"task": "app.jobs.check_all_accounts", "schedule": crontab(minute=0)},
        "daily-summaries": {
            "task": "app.jobs.send_all_summaries",
            "schedule": crontab(hour=12, minute=10),
        },
        "weekly-summaries": {
            "task": "app.jobs.send_all_weekly",
            "schedule": crontab(day_of_week=1, hour=12, minute=20),
        },
        "daily-traffic": {
            "task": "app.jobs.save_all_traffic",
            "schedule": crontab(hour=2, minute=30),
        },
    },
)

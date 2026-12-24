from celery import Celery
from celery.schedules import crontab
from kombu.transport.redis import Transport

from app.config import settings

# The worker asks Redis for jobs again after this long. New jobs still arrive at once, and
# hosted Redis has a monthly command limit that the default of 1 second would use up.
Transport.brpop_timeout = 15

# The live site is started by .github/workflows/scheduled-jobs.yml at the same minute.
HOURLY_MINUTE = 17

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
        "hourly-work": {"task": "app.jobs.run_due_work", "schedule": crontab(minute=HOURLY_MINUTE)},
    },
)

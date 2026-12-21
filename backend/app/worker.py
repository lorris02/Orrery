import logging
import threading

from celery.worker import WorkController, state

from app.celery_app import celery_app

STOP_SECONDS = 20

logger = logging.getLogger(__name__)
_stopping = threading.Event()
_thread: threading.Thread | None = None


def start() -> None:
    global _thread
    logging.basicConfig(level=logging.WARNING)
    logging.getLogger("celery").setLevel(logging.INFO)
    _stopping.clear()
    state.should_stop = None
    _thread = threading.Thread(target=_run, name="celery-worker", daemon=True)
    _thread.start()


def stop() -> None:
    _stopping.set()
    # The worker checks this flag between jobs and then shuts down.
    state.should_stop = 0
    if _thread is not None:
        _thread.join(STOP_SECONDS)


def _run() -> None:
    while not _stopping.is_set():
        try:
            WorkController(
                app=celery_app,
                pool="solo",
                concurrency=1,
                without_heartbeat=True,
                without_mingle=True,
                without_gossip=True,
            ).start()
        except Exception:
            logger.exception("The job worker stopped")
        # Without this pause a worker that keeps failing would restart in a tight loop.
        _stopping.wait(10)

"""
Job worker.

Run as its own process:   python -m app.jobs.worker
or inside the API process (RUN_WORKER_IN_PROCESS=true) via InProcessWorker,
for hosts where a separate worker service is not available.
"""

from __future__ import annotations

import logging
import os
import socket
import threading
import time

from app.db.config import settings

logger = logging.getLogger(__name__)

# Re-enqueue the daily scans at most this often (they dedupe per day anyway).
SCHEDULE_EVERY_SECONDS = 600


def _worker_id(suffix: str) -> str:
    return f"{socket.gethostname()}:{os.getpid()}:{suffix}"


def _loop(stop: threading.Event, worker_id: str) -> None:
    from app.db.database import SessionLocal
    from app.jobs.runner import drain, enqueue_daily_jobs

    last_schedule = 0.0
    while not stop.is_set():
        try:
            if time.monotonic() - last_schedule > SCHEDULE_EVERY_SECONDS:
                with SessionLocal() as session:
                    enqueue_daily_jobs(session)
                    session.commit()
                last_schedule = time.monotonic()
            drain(SessionLocal, worker_id)
        except Exception:  # noqa: BLE001 - keep the loop alive on DB hiccups
            logger.exception("worker loop error")
        stop.wait(settings.WORKER_POLL_SECONDS)


class InProcessWorker:
    """Runs the worker loop on a daemon thread inside the API process."""

    def __init__(self) -> None:
        self._stop = threading.Event()
        self._thread = threading.Thread(
            target=_loop, args=(self._stop, _worker_id("inproc")), daemon=True, name="job-worker"
        )

    def start(self) -> None:
        logger.info("Starting in-process job worker")
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        self._thread.join(timeout=10)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    stop = threading.Event()
    logger.info("Job worker started")
    try:
        _loop(stop, _worker_id("worker"))
    except KeyboardInterrupt:
        stop.set()


if __name__ == "__main__":
    main()

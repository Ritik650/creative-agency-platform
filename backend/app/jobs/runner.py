"""Shared logic used by the worker process, the in-process thread and the cron endpoint."""

from __future__ import annotations

import logging
import traceback
from datetime import date
from typing import Any

from sqlalchemy.orm import Session, sessionmaker

from app.jobs import queue
from app.jobs.handlers import DAILY_JOBS, HANDLERS

logger = logging.getLogger(__name__)


def enqueue_daily_jobs(session: Session, today: date | None = None) -> list[int]:
    """Enqueue today's scheduled scans. Safe to call often: the dedupe key keeps one per day."""
    day = (today or date.today()).isoformat()
    ids = []
    for kind in DAILY_JOBS:
        job_id = queue.enqueue(session, kind, {"today": day}, dedupe_key=f"{kind}:{day}")
        if job_id:
            ids.append(job_id)
    return ids


def run_one(session: Session, worker_id: str) -> dict[str, Any] | None:
    """Claim and run a single job. Returns a summary, or None if nothing was due."""
    job = queue.claim_next(session, worker_id)
    if job is None:
        session.commit()
        return None
    session.commit()  # make the claim visible before running

    handler = HANDLERS.get(job.kind)
    try:
        if handler is None:
            raise ValueError(f"unknown job kind: {job.kind}")
        result = handler(session, job.payload)
        queue.mark_done(session, job.id, result)
        session.commit()
        logger.info("job %s (%s) done: %s", job.id, job.kind, result)
        return {"id": job.id, "kind": job.kind, "status": "done", "result": result}
    except Exception as exc:  # noqa: BLE001 - a failing job must not kill the worker
        session.rollback()
        queue.mark_failed(session, job, f"{exc}\n{traceback.format_exc(limit=5)}")
        session.commit()
        logger.exception("job %s (%s) failed", job.id, job.kind)
        return {"id": job.id, "kind": job.kind, "status": "error", "error": str(exc)}


def drain(session_factory: sessionmaker[Session], worker_id: str, max_jobs: int = 50) -> list[dict[str, Any]]:
    """Run due jobs until none are left (or max_jobs)."""
    results = []
    with session_factory() as session:
        queue.requeue_stale(session)
        session.commit()
        for _ in range(max_jobs):
            summary = run_one(session, worker_id)
            if summary is None:
                break
            results.append(summary)
    return results

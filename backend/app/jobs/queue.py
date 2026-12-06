"""
Postgres-backed job queue.

Jobs live in the `jobs` table (migration 0003). Workers claim them with
`FOR UPDATE SKIP LOCKED`, so several workers can run without taking the same
job twice. Failed jobs are retried with exponential backoff until
`max_attempts`; jobs left `running` by a crashed worker are requeued.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


@dataclass
class Job:
    id: int
    kind: str
    payload: dict[str, Any]
    attempts: int
    max_attempts: int


def enqueue(
    session: Session,
    kind: str,
    payload: dict[str, Any] | None = None,
    *,
    run_at: datetime | None = None,
    dedupe_key: str | None = None,
    max_attempts: int = 3,
) -> int | None:
    """Add a job. Returns its id, or None when a job with the same dedupe_key exists."""
    row = session.execute(
        text(
            """
            INSERT INTO jobs (kind, payload, run_at, dedupe_key, max_attempts)
            VALUES (:kind, CAST(:payload AS JSONB), COALESCE(:run_at, NOW()), :dedupe_key, :max_attempts)
            ON CONFLICT (dedupe_key) WHERE dedupe_key IS NOT NULL DO NOTHING
            RETURNING id
            """
        ),
        {
            "kind": kind,
            "payload": json.dumps(payload or {}),
            "run_at": run_at,
            "dedupe_key": dedupe_key,
            "max_attempts": max_attempts,
        },
    ).fetchone()
    return row[0] if row else None


def claim_next(session: Session, worker_id: str) -> Job | None:
    """Atomically take the oldest due job, or return None if nothing is due."""
    row = session.execute(
        text(
            """
            UPDATE jobs
               SET status = 'running', locked_at = NOW(), locked_by = :worker,
                   attempts = attempts + 1
             WHERE id = (
                   SELECT id FROM jobs
                    WHERE status = 'queued' AND run_at <= NOW()
                    ORDER BY run_at, id
                    FOR UPDATE SKIP LOCKED
                    LIMIT 1)
            RETURNING id, kind, payload, attempts, max_attempts
            """
        ),
        {"worker": worker_id},
    ).fetchone()
    if row is None:
        return None
    payload = row[2] if isinstance(row[2], dict) else json.loads(row[2] or "{}")
    return Job(id=row[0], kind=row[1], payload=payload, attempts=row[3], max_attempts=row[4])


def mark_done(session: Session, job_id: int, result: dict[str, Any] | None = None) -> None:
    session.execute(
        text(
            """
            UPDATE jobs SET status = 'done', finished_at = NOW(), locked_at = NULL,
                   last_error = NULL, result = CAST(:result AS JSONB)
             WHERE id = :id
            """
        ),
        {"id": job_id, "result": json.dumps(result or {})},
    )


def mark_failed(session: Session, job: Job, error: str) -> None:
    """Retry with backoff (2, 4, 8... minutes) until max_attempts, then fail for good."""
    if job.attempts < job.max_attempts:
        session.execute(
            text(
                """
                UPDATE jobs SET status = 'queued', locked_at = NULL, locked_by = NULL,
                       last_error = :error,
                       run_at = NOW() + make_interval(mins => :delay)
                 WHERE id = :id
                """
            ),
            {"id": job.id, "error": error[:2000], "delay": 2 ** job.attempts},
        )
    else:
        session.execute(
            text(
                """
                UPDATE jobs SET status = 'failed', finished_at = NOW(), locked_at = NULL,
                       last_error = :error
                 WHERE id = :id
                """
            ),
            {"id": job.id, "error": error[:2000]},
        )


def requeue_stale(session: Session, older_than_minutes: int = 15) -> int:
    """Put back jobs whose worker died mid-run."""
    result = session.execute(
        text(
            """
            UPDATE jobs SET status = 'queued', locked_at = NULL, locked_by = NULL
             WHERE status = 'running'
               AND locked_at < NOW() - make_interval(mins => :mins)
            """
        ),
        {"mins": older_than_minutes},
    )
    return result.rowcount or 0

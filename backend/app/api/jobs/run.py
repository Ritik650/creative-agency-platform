"""
Cron trigger for background jobs.

Free hosting tiers sleep when idle and have no separate worker service, so a
scheduler outside the app (a GitHub Actions cron) calls this endpoint. It
enqueues today's scheduled scans and runs whatever is due.
"""

import hmac
import socket
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Header, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.config import settings
from app.db.dependencies import get_db
from app.jobs import queue
from app.jobs.runner import enqueue_daily_jobs, run_one

router = APIRouter()


class RunJobsResponse(BaseModel):
    enqueued: int
    ran: list[dict[str, Any]]


@router.post(
    "/run",
    response_model=RunJobsResponse,
    summary="Run due background jobs (cron trigger)",
    description="Enqueues today's scheduled scans and runs due jobs. Requires the X-Cron-Secret header.",
)
def run_due_jobs(
    db: Annotated[Session, Depends(get_db)],
    x_cron_secret: Annotated[str | None, Header()] = None,
    max_jobs: int = 20,
) -> RunJobsResponse:
    if not settings.CRON_SECRET:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
    if not x_cron_secret or not hmac.compare_digest(x_cron_secret, settings.CRON_SECRET):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid cron secret")

    queue.requeue_stale(db)
    enqueued = enqueue_daily_jobs(db)
    db.commit()

    ran = []
    worker_id = f"{socket.gethostname()}:cron"
    for _ in range(max(1, min(max_jobs, 100))):
        summary = run_one(db, worker_id)
        if summary is None:
            break
        ran.append(summary)
    return RunJobsResponse(enqueued=len(enqueued), ran=ran)

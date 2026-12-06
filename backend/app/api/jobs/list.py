"""Recent background jobs, for agency owners and ops admins."""

from datetime import datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth.dependencies import require_role
from app.db.dependencies import get_db

router = APIRouter()


class JobOut(BaseModel):
    id: int
    kind: str
    status: str
    attempts: int
    run_at: datetime
    finished_at: datetime | None
    last_error: str | None
    result: dict[str, Any] | None


@router.get(
    "/",
    response_model=list[JobOut],
    summary="List recent background jobs",
)
def list_jobs(
    db: Annotated[Session, Depends(get_db)],
    _user: Annotated[dict, Depends(require_role(["agency_owner", "ops_admin"]))],
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> list[JobOut]:
    rows = db.execute(
        text(
            """
            SELECT id, kind, status, attempts, run_at, finished_at, last_error, result
              FROM jobs ORDER BY id DESC LIMIT :limit
            """
        ),
        {"limit": limit},
    ).mappings().all()
    return [JobOut(**row) for row in rows]

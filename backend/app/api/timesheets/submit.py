"""
Submit timesheet API endpoint.

POST /api/timesheets/{timesheet_id}/submit — Submit a draft timesheet entry.
"""

from typing import Annotated
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.db.dependencies import get_db

router = APIRouter()


class SubmitTimesheetResponse(BaseModel):
    id: str
    status: str
    submittedAt: str


@router.post(
    "/{timesheet_id}/submit",
    response_model=SubmitTimesheetResponse,
    summary="Submit timesheet entry",
    description="Submit a draft timesheet entry for approval.",
    openapi_extra={
        "x-user-stories": "Story 2.1 - Effort Estimation and Capacity Monitoring"
    },
)
def submit_timesheet(
    timesheet_id: str,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> SubmitTimesheetResponse:
    role = current_user["role"]
    user_id = current_user["user_id"]

    timesheet_row = db.execute(
        text("SELECT id, user_id, status FROM timesheet_entries WHERE id = :tid"),
        {"tid": timesheet_id},
    ).fetchone()

    if not timesheet_row:
        raise HTTPException(status_code=404, detail="Timesheet entry not found")

    entry_id, entry_user_id, entry_status = timesheet_row

    if role not in ("agency_owner", "ops_admin") and entry_user_id != user_id:
        raise HTTPException(
            status_code=403, detail="You can only submit your own timesheet entries"
        )

    if entry_status != "draft":
        raise HTTPException(
            status_code=400,
            detail=f"Cannot submit timesheet with status '{entry_status}'",
        )

    submitted_at = datetime.now(timezone.utc).replace(tzinfo=None)

    db.execute(
        text("""
            UPDATE timesheet_entries 
            SET status = 'submitted', submitted_at = :submitted_at
            WHERE id = :id
        """),
        {"id": timesheet_id, "submitted_at": submitted_at},
    )
    db.commit()

    return SubmitTimesheetResponse(
        id=timesheet_id,
        status="submitted",
        submittedAt=submitted_at.isoformat(),
    )

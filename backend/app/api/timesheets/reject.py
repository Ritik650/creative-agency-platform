"""
Reject timesheet API endpoint.

POST /api/timesheets/{timesheet_id}/reject — Reject a submitted timesheet entry.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.db.dependencies import get_db

router = APIRouter()


class RejectTimesheetRequest(BaseModel):
    reason: str


class RejectTimesheetResponse(BaseModel):
    id: str
    status: str
    approvedBy: str
    rejectedReason: str


@router.post(
    "/{timesheet_id}/reject",
    response_model=RejectTimesheetResponse,
    summary="Reject timesheet entry",
    description="Reject a submitted timesheet entry with a reason. Requires appropriate role hierarchy.",
    openapi_extra={
        "x-user-stories": "Story 2.1 - Effort Estimation and Capacity Monitoring"
    },
)
def reject_timesheet(
    timesheet_id: str,
    data: RejectTimesheetRequest,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> RejectTimesheetResponse:
    role = current_user["role"]
    user_id = current_user["user_id"]

    if role not in ("agency_owner", "ops_admin", "project_manager"):
        raise HTTPException(
            status_code=403, detail="Insufficient permissions to reject timesheets"
        )

    if not data.reason or not data.reason.strip():
        raise HTTPException(status_code=400, detail="Rejection reason is required")

    timesheet_row = db.execute(
        text("""
            SELECT te.id, te.user_id, te.status, te.project_id, u.role AS entry_user_role
            FROM timesheet_entries te
            LEFT JOIN users u ON te.user_id = u.id
            WHERE te.id = :tid
        """),
        {"tid": timesheet_id},
    ).fetchone()

    if not timesheet_row:
        raise HTTPException(status_code=404, detail="Timesheet entry not found")

    entry_id, entry_user_id, entry_status, project_id, entry_user_role = timesheet_row

    if entry_status != "submitted":
        raise HTTPException(
            status_code=400,
            detail=f"Cannot reject timesheet with status '{entry_status}'",
        )

    if role == "agency_owner":
        if entry_user_id == user_id:
            raise HTTPException(
                status_code=403, detail="Cannot reject your own timesheet"
            )
    elif role == "ops_admin":
        if entry_user_role not in ("team_member", "project_manager"):
            raise HTTPException(
                status_code=403,
                detail="Can only reject team member and project manager timesheets",
            )
    elif role == "project_manager":
        if entry_user_role != "team_member":
            raise HTTPException(
                status_code=403, detail="Can only reject team member timesheets"
            )

        is_manager = db.execute(
            text(
                "SELECT 1 FROM projects WHERE id = :pid AND project_manager_id = :uid"
            ),
            {"pid": project_id, "uid": user_id},
        ).fetchone()

        if not is_manager:
            raise HTTPException(
                status_code=403,
                detail="Can only reject timesheets from your managed projects",
            )

    db.execute(
        text("""
            UPDATE timesheet_entries 
            SET status = 'rejected', approved_by = :approver_id, rejected_reason = :reason
            WHERE id = :id
        """),
        {"id": timesheet_id, "approver_id": user_id, "reason": data.reason.strip()},
    )
    db.commit()

    return RejectTimesheetResponse(
        id=timesheet_id,
        status="rejected",
        approvedBy=user_id,
        rejectedReason=data.reason.strip(),
    )

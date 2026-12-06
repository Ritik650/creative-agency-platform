"""
Timesheet detail API endpoint.

GET /api/timesheets/{timesheet_id} — Get single timesheet entry details.
"""

from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.db.dependencies import get_db

router = APIRouter()


class TimesheetDetail(BaseModel):
    id: str
    userId: str
    userName: str
    taskId: str
    taskTitle: str
    projectId: str
    projectName: str
    date: str
    hours: float
    description: str
    billable: bool
    status: str
    approvedBy: Optional[str] = None
    approvedByName: Optional[str] = None
    submittedAt: Optional[str] = None
    rejectedReason: Optional[str] = None


@router.get(
    "/{timesheet_id}",
    response_model=TimesheetDetail,
    summary="Get timesheet entry details",
    description="Get details of a single timesheet entry. User must be owner or have approval permissions.",
    openapi_extra={
        "x-user-stories": "Story 2.1 - Effort Estimation and Capacity Monitoring"
    },
)
def get_timesheet_detail(
    timesheet_id: str,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> TimesheetDetail:
    role = current_user["role"]
    user_id = current_user["user_id"]

    timesheet_row = db.execute(
        text("""
            SELECT 
                te.id,
                te.user_id,
                COALESCE(u.name, 'Unknown') AS user_name,
                te.task_id,
                COALESCE(t.title, 'Unknown') AS task_title,
                te.project_id,
                COALESCE(p.name, 'Unknown') AS project_name,
                te.date,
                te.hours,
                te.description,
                te.billable,
                te.status,
                te.approved_by,
                COALESCE(appr.name, 'Unknown') AS approver_name,
                te.submitted_at,
                te.rejected_reason
            FROM timesheet_entries te
            LEFT JOIN users u ON te.user_id = u.id
            LEFT JOIN tasks t ON te.task_id = t.id
            LEFT JOIN projects p ON te.project_id = p.id
            LEFT JOIN users appr ON te.approved_by = appr.id
            WHERE te.id = :tid
        """),
        {"tid": timesheet_id},
    ).fetchone()

    if not timesheet_row:
        raise HTTPException(status_code=404, detail="Timesheet entry not found")

    (
        entry_id,
        entry_user_id,
        user_name,
        task_id,
        task_title,
        project_id,
        project_name,
        date,
        hours,
        description,
        billable,
        status,
        approved_by,
        approver_name,
        submitted_at,
        rejected_reason,
    ) = timesheet_row

    has_access = False
    if role in ("agency_owner", "ops_admin"):
        has_access = True
    elif entry_user_id == user_id:
        has_access = True
    elif role == "project_manager":
        is_manager = db.execute(
            text(
                "SELECT 1 FROM projects WHERE id = :pid AND project_manager_id = :uid"
            ),
            {"pid": project_id, "uid": user_id},
        ).fetchone()
        if is_manager:
            has_access = True

    if not has_access:
        raise HTTPException(
            status_code=403, detail="You don't have access to this timesheet entry"
        )

    return TimesheetDetail(
        id=entry_id,
        userId=entry_user_id,
        userName=user_name,
        taskId=task_id,
        taskTitle=task_title,
        projectId=project_id,
        projectName=project_name,
        date=date.isoformat() if date else "",
        hours=float(hours),
        description=description or "",
        billable=billable,
        status=status,
        approvedBy=approved_by,
        approvedByName=approver_name if approved_by else None,
        submittedAt=submitted_at.isoformat() if submitted_at else None,
        rejectedReason=rejected_reason,
    )

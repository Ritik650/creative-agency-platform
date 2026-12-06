"""
User Timesheets API endpoint.

GET /api/timesheets/user — Get all timesheet entries for the current user.
"""

from typing import Annotated, Optional
from enum import Enum

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.db.dependencies import get_db

router = APIRouter()


class TimesheetStatus(str, Enum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    APPROVED = "approved"
    REJECTED = "rejected"


class TimesheetEntryItem(BaseModel):
    id: str
    userId: str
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
    submittedAt: Optional[str] = None
    rejectedReason: Optional[str] = None


class UserTimesheetsResponse(BaseModel):
    entries: list[TimesheetEntryItem]
    total: int


@router.get(
    "/user",
    response_model=UserTimesheetsResponse,
    summary="Get timesheets for current user",
    description="Get all timesheet entries for the authenticated user with optional filters.",
    openapi_extra={
        "x-user-stories": "Story 2.1 - Effort Estimation and Capacity Monitoring"
    },
)
def get_user_timesheets(
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    project_id: Annotated[
        Optional[str], Query(description="Filter by project ID")
    ] = None,
    status: Annotated[
        Optional[TimesheetStatus], Query(description="Filter by status")
    ] = None,
) -> UserTimesheetsResponse:
    role = current_user["role"]
    user_id = current_user["user_id"]

    valid_roles = [
        "agency_owner",
        "ops_admin",
        "client",
        "project_manager",
        "team_member",
    ]
    if role not in valid_roles:
        from fastapi import HTTPException

        raise HTTPException(status_code=403, detail="Insufficient permissions")

    base_query = """
        SELECT 
            te.id,
            te.user_id,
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
            te.submitted_at,
            te.rejected_reason
        FROM timesheet_entries te
        LEFT JOIN tasks t ON te.task_id = t.id
        LEFT JOIN projects p ON te.project_id = p.id
        WHERE te.user_id = :user_id
    """

    count_query = """
        SELECT COUNT(*)
        FROM timesheet_entries te
        WHERE te.user_id = :user_id
    """

    params: dict = {"user_id": user_id}

    filter_conditions = ""

    if project_id:
        filter_conditions += " AND te.project_id = :project_id"
        params["project_id"] = project_id

    if status:
        filter_conditions += " AND te.status = :status"
        params["status"] = status.value

    total_result = db.execute(text(count_query + filter_conditions), params)
    total = total_result.scalar() or 0

    order_clause = " ORDER BY te.date DESC"
    full_query = base_query + filter_conditions + order_clause

    result = db.execute(text(full_query), params)
    rows = result.fetchall()

    entries = [
        TimesheetEntryItem(
            id=r[0],
            userId=r[1],
            taskId=r[2],
            taskTitle=r[3],
            projectId=r[4],
            projectName=r[5],
            date=r[6].isoformat() if r[6] else "",
            hours=float(r[7]),
            description=r[8] or "",
            billable=r[9],
            status=r[10],
            approvedBy=r[11],
            submittedAt=r[12].isoformat() if r[12] else None,
            rejectedReason=r[13],
        )
        for r in rows
    ]

    return UserTimesheetsResponse(entries=entries, total=total)

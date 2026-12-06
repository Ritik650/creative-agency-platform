"""
Pending Approvals API endpoint.

GET /api/timesheets/pending-approval — Get timesheet entries pending approval for the current user.
"""

from typing import Annotated, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.db.dependencies import get_db

router = APIRouter()


class PendingApprovalItem(BaseModel):
    id: str
    userId: str
    userName: str
    userRole: str
    userJobTitle: Optional[str] = None
    taskId: str
    taskTitle: str
    projectId: str
    projectName: str
    date: str
    hours: float
    description: str
    billable: bool
    status: str
    submittedAt: Optional[str] = None


class PendingApprovalsResponse(BaseModel):
    entries: list[PendingApprovalItem]
    total: int


@router.get(
    "/pending-approval",
    response_model=PendingApprovalsResponse,
    summary="Get timesheets pending approval",
    description="Get all submitted timesheet entries that the current user can approve based on role hierarchy.",
    openapi_extra={
        "x-user-stories": "Story 2.1 - Effort Estimation and Capacity Monitoring"
    },
)
def get_pending_approvals(
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> PendingApprovalsResponse:
    from fastapi import HTTPException

    role = current_user["role"]
    user_id = current_user["user_id"]

    can_approve = role in ("agency_owner", "ops_admin", "project_manager")
    if not can_approve:
        return PendingApprovalsResponse(entries=[], total=0)

    base_query = """
        SELECT 
            te.id,
            te.user_id,
            COALESCE(u.name, 'Unknown') AS user_name,
            u.role AS user_role,
            u.job_title AS user_job_title,
            te.task_id,
            COALESCE(t.title, 'Unknown') AS task_title,
            te.project_id,
            COALESCE(p.name, 'Unknown') AS project_name,
            te.date,
            te.hours,
            te.description,
            te.billable,
            te.status,
            te.submitted_at
        FROM timesheet_entries te
        LEFT JOIN users u ON te.user_id = u.id
        LEFT JOIN tasks t ON te.task_id = t.id
        LEFT JOIN projects p ON te.project_id = p.id
        WHERE te.status = 'submitted'
    """

    params: dict = {}

    if role == "agency_owner":
        role_filter = " AND te.user_id != :user_id"
        params["user_id"] = user_id
    elif role == "ops_admin":
        role_filter = " AND u.role IN ('team_member', 'project_manager')"
    elif role == "project_manager":
        role_filter = """
            AND u.role = 'team_member'
            AND te.project_id IN (
                SELECT id FROM projects WHERE project_manager_id = :user_id
            )
        """
        params["user_id"] = user_id
    else:
        role_filter = " AND 1=0"

    count_query = """
        SELECT COUNT(*)
        FROM timesheet_entries te
        LEFT JOIN users u ON te.user_id = u.id
        WHERE te.status = 'submitted'
    """

    total_result = db.execute(text(count_query + role_filter), params)
    total = total_result.scalar() or 0

    order_clause = " ORDER BY te.submitted_at ASC"
    full_query = base_query + role_filter + order_clause

    result = db.execute(text(full_query), params)
    rows = result.fetchall()

    entries = [
        PendingApprovalItem(
            id=r[0],
            userId=r[1],
            userName=r[2],
            userRole=r[3],
            userJobTitle=r[4],
            taskId=r[5],
            taskTitle=r[6],
            projectId=r[7],
            projectName=r[8],
            date=r[9].isoformat() if r[9] else "",
            hours=float(r[10]),
            description=r[11] or "",
            billable=r[12],
            status=r[13],
            submittedAt=r[14].isoformat() if r[14] else None,
        )
        for r in rows
    ]

    return PendingApprovalsResponse(entries=entries, total=total)

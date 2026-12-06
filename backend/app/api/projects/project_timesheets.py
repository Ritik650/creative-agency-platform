"""
Project Timesheets API endpoint.

GET /api/projects/{project_id}/timesheets — Get all timesheet entries for a project
with a summary of billable/non-billable/total hours.
"""

from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.db.dependencies import get_db

router = APIRouter()


# =========================
# Schemas
# =========================


class TimesheetEntryItem(BaseModel):
    id: str
    userId: str
    userName: str
    taskId: str
    taskTitle: str
    projectId: str
    date: str
    hours: float
    description: str
    billable: bool
    status: str
    approvedBy: Optional[str] = None
    submittedAt: Optional[str] = None
    rejectedReason: Optional[str] = None


class TimesheetSummary(BaseModel):
    billable: float
    nonBillable: float
    total: float


class ProjectTimesheetResponse(BaseModel):
    entries: list[TimesheetEntryItem]
    summary: TimesheetSummary


# =========================
# Endpoint
# =========================


@router.get(
    "/{project_id}/timesheets",
    response_model=ProjectTimesheetResponse,
    summary="Get project timesheets",
    description="Get all timesheet entries for a project with a summary of hours.",
    openapi_extra={"x-user-stories": ["Story 2.1 - Effort Estimation and Capacity Monitoring", "Story 3.1 - Controlled Expense Authorization", "Story 3.3 - Client Data Isolation"]},
)
def get_project_timesheets(
    project_id: str,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ProjectTimesheetResponse:
    """
    Get timesheet entries for a project.

    Access control mirrors the project detail endpoint:
    - agency_owner, ops_admin: any project
    - project_manager: only their managed projects
    - team_member: only projects they belong to
    - client: only their client's projects
    """
    role = current_user["role"]
    user_id = current_user["user_id"]

    # =========================
    # Project Exists
    # =========================
    project_row = db.execute(
        text("SELECT id FROM projects WHERE id = :pid"),
        {"pid": project_id},
    ).fetchone()

    if not project_row:
        raise HTTPException(status_code=404, detail="Project not found")

    # =========================
    # RBAC
    # =========================
    if role not in ("agency_owner", "ops_admin"):
        has_access = False

        if role == "project_manager":
            has_access = (
                db.execute(
                    text(
                        "SELECT 1 FROM projects WHERE id = :pid AND project_manager_id = :uid"
                    ),
                    {"pid": project_id, "uid": user_id},
                ).fetchone()
                is not None
            )

        elif role == "team_member":
            has_access = (
                db.execute(
                    text(
                        "SELECT 1 FROM project_team_members WHERE project_id = :pid AND user_id = :uid"
                    ),
                    {"pid": project_id, "uid": user_id},
                ).fetchone()
                is not None
            )

        elif role == "client":
            has_access = (
                db.execute(
                    text("""
                    SELECT 1 FROM projects p
                    WHERE p.id = :pid
                    AND p.client_id IN (SELECT id FROM clients WHERE user_id = :uid)
                """),
                    {"pid": project_id, "uid": user_id},
                ).fetchone()
                is not None
            )

        if not has_access:
            raise HTTPException(
                status_code=403, detail="You don't have access to this project"
            )

    # =========================
    # Fetch Timesheet Entries
    # =========================
    rows = db.execute(
        text("""
            SELECT
                te.id, te.user_id, COALESCE(u.name, 'Unknown') AS user_name,
                te.task_id, COALESCE(t.title, 'Unknown') AS task_title,
                te.project_id, te.date, te.hours, te.description,
                te.billable, te.status, te.approved_by,
                te.submitted_at, te.rejected_reason
            FROM timesheet_entries te
            LEFT JOIN users u ON te.user_id = u.id
            LEFT JOIN tasks t ON te.task_id = t.id
            WHERE te.project_id = :project_id
            ORDER BY te.date DESC
        """),
        {"project_id": project_id},
    ).fetchall()

    entries = [
        TimesheetEntryItem(
            id=r[0],
            userId=r[1],
            userName=r[2],
            taskId=r[3],
            taskTitle=r[4],
            projectId=r[5],
            date=r[6].isoformat() if r[6] else "",
            hours=float(r[7]),
            description=r[8],
            billable=r[9],
            status=r[10],
            approvedBy=r[11],
            submittedAt=r[12].isoformat() if r[12] else None,
            rejectedReason=r[13],
        )
        for r in rows
    ]

    # =========================
    # Summary
    # =========================
    summary_row = db.execute(
        text("""
            SELECT
                COALESCE(SUM(CASE WHEN billable = true THEN hours ELSE 0 END), 0) AS billable,
                COALESCE(SUM(CASE WHEN billable = false THEN hours ELSE 0 END), 0) AS non_billable,
                COALESCE(SUM(hours), 0) AS total
            FROM timesheet_entries
            WHERE project_id = :project_id
        """),
        {"project_id": project_id},
    ).fetchone()

    summary = TimesheetSummary(
        billable=float(summary_row[0]),
        nonBillable=float(summary_row[1]),
        total=float(summary_row[2]),
    )

    return ProjectTimesheetResponse(entries=entries, summary=summary)

"""
Task Detail API endpoint.

Retrieve detailed information about a specific task, including its
associated project, milestone, assignee, timesheet entries, and deliverable.
"""

from typing import Annotated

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

class ProjectManagerSummary(BaseModel):
    id: str
    name: str


class ProjectSummary(BaseModel):
    id: str
    name: str
    status: str
    projectManager: ProjectManagerSummary | None = None


class MilestoneSummary(BaseModel):
    id: str
    title: str
    status: str


class AssigneeSummary(BaseModel):
    id: str
    name: str
    role: str
    jobTitle: str | None


class TimesheetEntry(BaseModel):
    id: str
    date: str
    hours: float
    description: str
    status: str


class DeliverableSummary(BaseModel):
    id: str
    title: str
    status: str


class TaskDetailResponse(BaseModel):
    id: str
    projectId: str
    project: ProjectSummary
    milestoneId: str
    milestone: MilestoneSummary
    title: str
    description: str | None
    assignedTo: str
    assignee: AssigneeSummary
    status: str
    priority: str
    estimatedHours: int | None
    loggedHours: int | None
    dueDate: str | None
    completedAt: str | None
    tags: list[str]
    timesheetEntries: list[TimesheetEntry]
    deliverable: DeliverableSummary | None


# =========================
# Endpoint
# =========================

@router.get(
    "/{task_id}",
    response_model=TaskDetailResponse,
    summary="Get task details",
    description="Retrieve detailed information about a specific task including timesheet entries and deliverable.",
    openapi_extra={"x-user-stories": "Story 2.1 - Effort Estimation and Capacity Monitoring, Story 2.2 - Sequential Deliverable Versioning, Story 3.3 - Client Data Isolation"},
)
def get_task_detail(
    task_id: str,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> TaskDetailResponse:
    """
    Get detailed information about a task by ID.

    Access control:
    - agency_owner, ops_admin: any task
    - project_manager: tasks in their managed projects
    - team_member: tasks assigned to them
    - client: tasks in their client's projects

    Returns:
        TaskDetailResponse: Full task detail with nested project, milestone, assignee, entries.
    """
    role = current_user["role"]
    user_id = current_user["user_id"]

    # =========================
    # Fetch Task Row
    # =========================
    task_row = db.execute(
        text("""
            SELECT t.id, t.project_id, p.name AS project_name, p.status AS project_status,
                   t.milestone_id, m.title AS milestone_title, m.status AS milestone_status,
                   t.title, t.description,
                   t.assigned_to, u.name AS assignee_name, u.role AS assignee_role, u.job_title AS assignee_job_title,
                   t.status, t.priority,
                   t.estimated_hours, t.logged_hours,
                   t.due_date, t.completed_at, t.tags,
                   pm.id AS pm_id, pm.name AS pm_name
            FROM tasks t
            JOIN projects p ON t.project_id = p.id
            JOIN milestones m ON t.milestone_id = m.id
            JOIN users u ON t.assigned_to = u.id
            JOIN users pm ON p.project_manager_id = pm.id
            WHERE t.id = :task_id
        """),
        {"task_id": task_id},
    ).fetchone()

    if not task_row:
        raise HTTPException(status_code=404, detail="Task not found")

    (
        tid, project_id, project_name, project_status,
        milestone_id, milestone_title, milestone_status,
        title, description,
        assigned_to, assignee_name, assignee_role, assignee_job_title,
        status, priority,
        estimated_hours, logged_hours,
        due_date, completed_at, tags,
        pm_id, pm_name,
    ) = task_row

    # =========================
    # Access Control
    # =========================
    if role not in ["agency_owner", "ops_admin"]:
        has_access = False

        if role == "project_manager":
            result = db.execute(
                text("SELECT 1 FROM projects WHERE id = :pid AND project_manager_id = :uid"),
                {"pid": project_id, "uid": user_id},
            )
            has_access = result.fetchone() is not None

        elif role == "team_member":
            has_access = assigned_to == user_id

        elif role == "client":
            result = db.execute(
                text("""
                    SELECT 1 FROM projects p
                    WHERE p.id = :pid
                    AND p.client_id IN (SELECT id FROM clients WHERE user_id = :uid)
                """),
                {"pid": project_id, "uid": user_id},
            )
            has_access = result.fetchone() is not None

        if not has_access:
            raise HTTPException(status_code=403, detail="You don't have access to this task")

    # =========================
    # Fetch Timesheet Entries
    # =========================
    ts_rows = db.execute(
        text("""
            SELECT id, date, hours, description, status
            FROM timesheet_entries
            WHERE task_id = :task_id
            ORDER BY date ASC
        """),
        {"task_id": task_id},
    ).fetchall()

    timesheet_entries = [
        TimesheetEntry(
            id=r[0],
            date=r[1].isoformat() if r[1] else "",
            hours=float(r[2]),
            description=r[3],
            status=r[4],
        )
        for r in ts_rows
    ]

    # =========================
    # Fetch Deliverable
    # =========================
    dlv_row = db.execute(
        text("""
            SELECT id, title, status
            FROM deliverables
            WHERE task_id = :task_id
            LIMIT 1
        """),
        {"task_id": task_id},
    ).fetchone()

    deliverable = (
        DeliverableSummary(id=dlv_row[0], title=dlv_row[1], status=dlv_row[2])
        if dlv_row else None
    )

    # =========================
    # Build Response
    # =========================
    return TaskDetailResponse(
        id=tid,
        projectId=project_id,
        project=ProjectSummary(
            id=project_id,
            name=project_name,
            status=project_status,
            projectManager=ProjectManagerSummary(id=pm_id, name=pm_name)
        ),
        milestoneId=milestone_id,
        milestone=MilestoneSummary(id=milestone_id, title=milestone_title, status=milestone_status),
        title=title,
        description=description,
        assignedTo=assigned_to,
        assignee=AssigneeSummary(
            id=assigned_to,
            name=assignee_name,
            role=assignee_role,
            jobTitle=assignee_job_title,
        ),
        status=status,
        priority=priority,
        estimatedHours=estimated_hours,
        loggedHours=logged_hours,
        dueDate=due_date.isoformat() if due_date else None,
        completedAt=completed_at.isoformat() if completed_at else None,
        tags=tags or [],
        timesheetEntries=timesheet_entries,
        deliverable=deliverable,
    )

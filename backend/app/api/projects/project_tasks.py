"""
Project Tasks API endpoint.

GET /api/projects/{projectId}/tasks — Get all tasks for a project with
optional filtering by status, milestone, and assignee.
"""

from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.db.dependencies import get_db

router = APIRouter()


# =========================
# Schemas
# =========================

class ProjectTaskItem(BaseModel):
    id: str
    projectId: str
    milestoneId: str
    milestoneTitle: str
    title: str
    description: str | None
    assignedTo: str
    assignedToName: str
    status: str
    priority: str
    estimatedHours: int | None
    loggedHours: int | None
    dueDate: str | None
    tags: list[str]


class ProjectTaskStats(BaseModel):
    total: int
    todo: int
    inProgress: int
    inReview: int
    done: int
    blocked: int


class ProjectTasksResponse(BaseModel):
    tasks: list[ProjectTaskItem]
    stats: ProjectTaskStats


# =========================
# Endpoint
# =========================

@router.get(
    "/{project_id}/tasks",
    response_model=ProjectTasksResponse,
    summary="Get project tasks",
    description="Get all tasks for a project with optional filtering by status, milestone, and assignee.",
    openapi_extra={"x-user-stories": ["Story 1.6 - Task Creation Restricted to Approved Scope", "Story 2.1 - Effort Estimation and Capacity Monitoring", "Story 3.3 - Client Data Isolation"]},
)
def get_project_tasks(
    project_id: str,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    status: Optional[str] = Query(None, description="Filter by status"),
    milestoneId: Optional[str] = Query(None, description="Filter by milestone"),
    assignedTo: Optional[str] = Query(None, description="Filter by assignee"),
) -> ProjectTasksResponse:
    """
    Get tasks for a project.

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
            has_access = db.execute(
                text("SELECT 1 FROM projects WHERE id = :pid AND project_manager_id = :uid"),
                {"pid": project_id, "uid": user_id},
            ).fetchone() is not None

        elif role == "team_member":
            has_access = db.execute(
                text("SELECT 1 FROM project_team_members WHERE project_id = :pid AND user_id = :uid"),
                {"pid": project_id, "uid": user_id},
            ).fetchone() is not None

        elif role == "client":
            has_access = db.execute(
                text("""
                    SELECT 1 FROM projects p
                    WHERE p.id = :pid
                    AND p.client_id IN (SELECT id FROM clients WHERE user_id = :uid)
                """),
                {"pid": project_id, "uid": user_id},
            ).fetchone() is not None

        if not has_access:
            raise HTTPException(status_code=403, detail="You don't have access to this project")

    # =========================
    # Build Filters
    # =========================
    filters = ["t.project_id = :project_id"]
    params: dict = {"project_id": project_id}

    if status:
        filters.append("t.status = :status")
        params["status"] = status

    if milestoneId:
        filters.append("t.milestone_id = :milestone_id")
        params["milestone_id"] = milestoneId

    if assignedTo:
        filters.append("t.assigned_to = :assigned_to")
        params["assigned_to"] = assignedTo

    where_clause = " AND ".join(filters)

    # =========================
    # Fetch Tasks
    # =========================
    rows = db.execute(
        text(f"""
            SELECT
                t.id, t.project_id, t.milestone_id, COALESCE(m.title, '') AS milestone_title,
                t.title, t.description, t.assigned_to, COALESCE(u.name, 'Unassigned') AS assignee_name,
                t.status, t.priority, t.estimated_hours, t.logged_hours,
                t.due_date, t.tags
            FROM tasks t
            LEFT JOIN milestones m ON t.milestone_id = m.id
            LEFT JOIN users u ON t.assigned_to = u.id
            WHERE {where_clause}
            ORDER BY t.due_date ASC NULLS LAST, t.priority DESC
        """),
        params,
    ).fetchall()

    tasks = [
        ProjectTaskItem(
            id=r[0],
            projectId=r[1],
            milestoneId=r[2],
            milestoneTitle=r[3],
            title=r[4],
            description=r[5],
            assignedTo=r[6],
            assignedToName=r[7],
            status=r[8],
            priority=r[9],
            estimatedHours=r[10],
            loggedHours=r[11],
            dueDate=r[12].isoformat() if r[12] else None,
            tags=r[13] or [],
        )
        for r in rows
    ]

    # =========================
    # Stats (always over full project, ignoring filters)
    # =========================
    stats_row = db.execute(
        text("""
            SELECT
                COUNT(*) AS total,
                COALESCE(SUM(CASE WHEN status = 'todo'        THEN 1 ELSE 0 END), 0),
                COALESCE(SUM(CASE WHEN status = 'in_progress' THEN 1 ELSE 0 END), 0),
                COALESCE(SUM(CASE WHEN status = 'in_review'   THEN 1 ELSE 0 END), 0),
                COALESCE(SUM(CASE WHEN status = 'done'        THEN 1 ELSE 0 END), 0),
                COALESCE(SUM(CASE WHEN status = 'blocked'     THEN 1 ELSE 0 END), 0)
            FROM tasks
            WHERE project_id = :project_id
        """),
        {"project_id": project_id},
    ).fetchone()

    stats = ProjectTaskStats(
        total=stats_row[0],
        todo=stats_row[1],
        inProgress=stats_row[2],
        inReview=stats_row[3],
        done=stats_row[4],
        blocked=stats_row[5],
    )

    return ProjectTasksResponse(tasks=tasks, stats=stats)

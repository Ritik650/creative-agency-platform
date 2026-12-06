"""
Project Milestones API endpoint.

GET /api/projects/{projectId}/milestones — Get all milestones for a project
with task counts per milestone.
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


class ProjectMilestoneItem(BaseModel):
    """A single milestone item for a project."""

    id: str
    projectId: str
    title: str
    description: str
    dueDate: str
    status: str
    order: int
    totalTasks: int
    completedTasks: int


class ProjectMilestoneStats(BaseModel):
    """Aggregate stats for milestones in a project."""

    total: int
    pending: int
    inProgress: int
    completed: int
    overdue: int


class ProjectMilestonesResponse(BaseModel):
    milestones: list[ProjectMilestoneItem]
    stats: ProjectMilestoneStats


# =========================
# Endpoint
# =========================


@router.get(
    "/{project_id}/milestones",
    response_model=ProjectMilestonesResponse,
    summary="Get project milestones",
    description="Get all milestones for a project with task counts and aggregate stats.",
    openapi_extra={"x-user-stories": ["Story 1.3 - Automated Milestone Status Tracking", "Story 3.3 - Client Data Isolation"]},
)
def get_project_milestones(
    project_id: str,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ProjectMilestonesResponse:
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
    # Fetch Milestones with Task Counts
    # =========================
    rows = db.execute(
        text("""
            SELECT
                m.id,
                m.project_id,
                m.title,
                m.description,
                m.due_date,
                m.status,
                m."order",
                COALESCE(tc.total_tasks, 0) AS total_tasks,
                COALESCE(tc.completed_tasks, 0) AS completed_tasks
            FROM milestones m
            LEFT JOIN LATERAL (
                SELECT
                    COUNT(*) AS total_tasks,
                    COALESCE(SUM(CASE WHEN t.status = 'done' THEN 1 ELSE 0 END), 0) AS completed_tasks
                FROM tasks t
                WHERE t.milestone_id = m.id
            ) tc ON true
            WHERE m.project_id = :project_id
            ORDER BY m."order" ASC
        """),
        {"project_id": project_id},
    ).fetchall()

    milestones = [
        ProjectMilestoneItem(
            id=r[0],
            projectId=r[1],
            title=r[2],
            description=r[3],
            dueDate=r[4].isoformat(),
            status=r[5],
            order=r[6],
            totalTasks=r[7],
            completedTasks=r[8],
        )
        for r in rows
    ]

    # =========================
    # Stats
    # =========================
    stats_row = db.execute(
        text("""
            SELECT
                COUNT(*) AS total,
                COALESCE(SUM(CASE WHEN status = 'pending'      THEN 1 ELSE 0 END), 0),
                COALESCE(SUM(CASE WHEN status = 'in_progress'  THEN 1 ELSE 0 END), 0),
                COALESCE(SUM(CASE WHEN status = 'completed'    THEN 1 ELSE 0 END), 0),
                COALESCE(SUM(CASE WHEN status = 'overdue'      THEN 1 ELSE 0 END), 0)
            FROM milestones
            WHERE project_id = :project_id
        """),
        {"project_id": project_id},
    ).fetchone()

    stats = ProjectMilestoneStats(
        total=stats_row[0],
        pending=stats_row[1],
        inProgress=stats_row[2],
        completed=stats_row[3],
        overdue=stats_row[4],
    )

    return ProjectMilestonesResponse(milestones=milestones, stats=stats)

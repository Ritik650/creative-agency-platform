"""
Project Activity API endpoint.

GET /api/projects/{projectId}/activity — Get all activity log entries for a project
with resolved user names.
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


class ActivityLogItem(BaseModel):
    """A single activity log entry."""

    id: str
    projectId: str
    userId: str
    userName: str
    type: str
    description: str
    metadata: Optional[dict] = None
    timestamp: str


class ProjectActivityResponse(BaseModel):
    activities: list[ActivityLogItem]


# =========================
# Endpoint
# =========================


@router.get(
    "/{project_id}/activity",
    response_model=ProjectActivityResponse,
    summary="Get project activity",
    description="Get all activity log entries for a project with resolved user names.",
    openapi_extra={"x-user-stories": ["Story 1.4 - Centralized Project Brief Documentation", "Story 3.3 - Client Data Isolation"]},
)
def get_project_activity(
    project_id: str,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ProjectActivityResponse:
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
    # Fetch Activity Log
    # =========================
    rows = db.execute(
        text("""
            SELECT
                al.id,
                al.project_id,
                al.user_id,
                COALESCE(u.name, 'Unknown') AS user_name,
                al.type,
                al.description,
                al.metadata,
                al.timestamp
            FROM activity_log al
            LEFT JOIN users u ON al.user_id = u.id
            WHERE al.project_id = :project_id
            ORDER BY al.timestamp DESC
        """),
        {"project_id": project_id},
    ).fetchall()

    activities = [
        ActivityLogItem(
            id=r[0],
            projectId=r[1],
            userId=r[2],
            userName=r[3],
            type=r[4],
            description=r[5],
            metadata=r[6] if r[6] else None,
            timestamp=r[7].isoformat(),
        )
        for r in rows
    ]

    return ProjectActivityResponse(activities=activities)

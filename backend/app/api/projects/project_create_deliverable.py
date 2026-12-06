"""
Create Deliverable API endpoint.

POST /api/projects/{projectId}/deliverables — Create a new deliverable for a project.
The assignedTo is derived from the task (server-side), not from the client request.
An initial deliverable version (1.0) is also created automatically.
"""

import uuid
from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.db.dependencies import get_db

router = APIRouter()


# =========================
# Schemas
# =========================


class CreateDeliverableRequest(BaseModel):
    """Request body for creating a new deliverable."""

    title: str = Field(..., min_length=1, max_length=255, description="Deliverable title")
    description: str = Field("", max_length=5000, description="Deliverable description")
    milestoneId: str = Field(..., min_length=1, description="Milestone ID")
    taskId: str = Field(..., min_length=1, description="Task ID")


class CreateDeliverableResponse(BaseModel):
    """Response after creating a deliverable."""

    id: str
    projectId: str
    milestoneId: str
    taskId: str
    title: str
    description: str
    assignedTo: str
    assignedToName: str
    status: str
    currentVersion: str
    approvedBy: str | None = None
    approvedByName: str | None = None
    approvedAt: str | None = None


# =========================
# Endpoint
# =========================


def _generate_id(prefix: str) -> str:
    """Generate a unique ID with the given prefix."""
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


@router.post(
    "/{project_id}/deliverables",
    response_model=CreateDeliverableResponse,
    status_code=201,
    summary="Create a deliverable",
    description="Create a new deliverable for a project. The assignee is derived from the task.",
    openapi_extra={"x-user-stories": ["Story 2.2 - Sequential Deliverable Versioning", "Story 3.3 - Client Data Isolation"]},
)
def create_deliverable(
    project_id: str,
    body: CreateDeliverableRequest,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> CreateDeliverableResponse:
    role = current_user["role"]
    user_id = current_user["user_id"]

    # =========================
    # RBAC — only agency_owner, ops_admin, project_manager
    # =========================
    if role not in ("agency_owner", "ops_admin", "project_manager"):
        raise HTTPException(
            status_code=403,
            detail="You don't have permission to create deliverables",
        )

    # =========================
    # Project Exists
    # =========================
    project_row = db.execute(
        text("SELECT id FROM projects WHERE id = :pid"),
        {"pid": project_id},
    ).fetchone()

    if not project_row:
        raise HTTPException(status_code=404, detail="Project not found")

    # Project manager can only create for their own projects
    if role == "project_manager":
        pm_check = db.execute(
            text("SELECT 1 FROM projects WHERE id = :pid AND project_manager_id = :uid"),
            {"pid": project_id, "uid": user_id},
        ).fetchone()
        if pm_check is None:
            raise HTTPException(
                status_code=403,
                detail="You don't have access to this project",
            )

    # =========================
    # Validate Task belongs to project & get assigned_to
    # =========================
    task_row = db.execute(
        text("""
            SELECT t.id, t.assigned_to, t.milestone_id, COALESCE(u.name, 'Unassigned')
            FROM tasks t
            LEFT JOIN users u ON t.assigned_to = u.id
            WHERE t.id = :task_id AND t.project_id = :project_id
        """),
        {"task_id": body.taskId, "project_id": project_id},
    ).fetchone()

    if not task_row:
        raise HTTPException(
            status_code=404,
            detail="Task not found in this project",
        )

    task_id = task_row[0]
    assigned_to = task_row[1]
    task_milestone_id = task_row[2]
    assigned_to_name = task_row[3]

    # =========================
    # Validate Milestone belongs to project
    # =========================
    milestone_row = db.execute(
        text("SELECT 1 FROM milestones WHERE id = :mid AND project_id = :pid"),
        {"mid": body.milestoneId, "pid": project_id},
    ).fetchone()

    if not milestone_row:
        raise HTTPException(
            status_code=404,
            detail="Milestone not found in this project",
        )

    # =========================
    # Create Deliverable
    # =========================
    deliverable_id = _generate_id("dlv")
    now = datetime.now(timezone.utc)

    db.execute(
        text("""
            INSERT INTO deliverables (id, project_id, milestone_id, task_id, title, description, assigned_to, status, current_version)
            VALUES (:id, :project_id, :milestone_id, :task_id, :title, :description, :assigned_to, 'in_progress', '0')
        """),
        {
            "id": deliverable_id,
            "project_id": project_id,
            "milestone_id": body.milestoneId,
            "task_id": task_id,
            "title": body.title.strip(),
            "description": body.description.strip(),
            "assigned_to": assigned_to,
        },
    )

    # =========================
    # Create Initial Version (1.0)
    # =========================
    version_id = _generate_id("dv")

    db.execute(
        text("""
            INSERT INTO deliverable_versions
                (id, deliverable_id, version, uploaded_by, uploaded_at, note, file_url,
                 agency_approval_status, client_approval_status)
            VALUES
                (:id, :deliverable_id, '1.0', :uploaded_by, :uploaded_at, 'Initial submission', '',
                 'pending', 'pending')
        """),
        {
            "id": version_id,
            "deliverable_id": deliverable_id,
            "uploaded_by": assigned_to,
            "uploaded_at": now,
        },
    )

    db.commit()

    return CreateDeliverableResponse(
        id=deliverable_id,
        projectId=project_id,
        milestoneId=body.milestoneId,
        taskId=task_id,
        title=body.title.strip(),
        description=body.description.strip(),
        assignedTo=assigned_to,
        assignedToName=assigned_to_name,
        status="in_progress",
        currentVersion="0",
        approvedBy=None,
        approvedByName=None,
        approvedAt=None,
    )
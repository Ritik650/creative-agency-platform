"""
Task Creation API endpoint.

POST /api/tasks — Create a new task in a project milestone.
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

class CreateTaskRequest(BaseModel):
    projectId: str
    milestoneId: str
    title: str
    description: str | None = None
    assignedTo: str
    status: str = "todo"
    priority: str = "medium"
    estimatedHours: int | None = None
    dueDate: str | None = None
    tags: list[str] = []
    addToProject: bool = False


class CreateTaskResponse(BaseModel):
    id: str
    projectId: str
    milestoneId: str
    title: str
    description: str | None
    assignedTo: str
    status: str
    priority: str
    estimatedHours: int | None
    loggedHours: int
    dueDate: str | None
    tags: list[str]


# =========================
# Endpoint
# =========================

@router.post(
    "/",
    response_model=CreateTaskResponse,
    status_code=201,
    summary="Create a task",
    description="Create a new task in a project milestone. Assignee must be a team member of the project.",
    openapi_extra={"x-user-stories": "Story 1.6 - Task Creation Restricted to Approved Scope, Story 2.1 - Effort Estimation and Capacity Monitoring, Story 3.3 - Client Data Isolation"},
)
def create_task(
    body: CreateTaskRequest,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> CreateTaskResponse:
    """
    Create a new task.

    Access control:
    - agency_owner, ops_admin: can create tasks in any project
    - project_manager: can only create tasks in their managed projects
    - team_member, client: forbidden

    Validations:
    - Milestone must belong to the specified project
    - Assignee must be a team member of the project
    """
    role = current_user["role"]
    user_id = current_user["user_id"]

    # =========================
    # RBAC
    # =========================
    if role not in ["agency_owner", "ops_admin", "project_manager"]:
        raise HTTPException(status_code=403, detail="You don't have permission to create tasks")

    if role == "project_manager":
        result = db.execute(
            text("SELECT 1 FROM projects WHERE id = :pid AND project_manager_id = :uid"),
            {"pid": body.projectId, "uid": user_id},
        )
        if result.fetchone() is None:
            raise HTTPException(
                status_code=403,
                detail="You don't have permission to create tasks in this project",
            )

    # =========================
    # Validate Project
    # =========================
    project_row = db.execute(
        text("SELECT id FROM projects WHERE id = :pid"),
        {"pid": body.projectId},
    ).fetchone()
    if not project_row:
        raise HTTPException(status_code=400, detail="Project not found")

    # =========================
    # Validate Milestone
    # =========================
    milestone_row = db.execute(
        text("SELECT id FROM milestones WHERE id = :mid AND project_id = :pid"),
        {"mid": body.milestoneId, "pid": body.projectId},
    ).fetchone()
    if not milestone_row:
        raise HTTPException(
            status_code=400,
            detail="Milestone does not belong to the specified project",
        )

    # =========================
    # Validate Assignee
    # =========================
    member_row = db.execute(
        text("""
            SELECT 1 FROM project_team_members
            WHERE project_id = :pid AND user_id = :uid
        """),
        {"pid": body.projectId, "uid": body.assignedTo},
    ).fetchone()
    if not member_row:
        if body.addToProject:
            # Add the user to the project team
            db.execute(
                text("""
                    INSERT INTO project_team_members (project_id, user_id)
                    VALUES (:pid, :uid)
                """),
                {"pid": body.projectId, "uid": body.assignedTo},
            )
        else:
            raise HTTPException(
                status_code=400,
                detail="Assignee is not a team member of this project",
            )

    # =========================
    # Generate Task ID
    # =========================
    last_id = db.execute(
        text("SELECT id FROM tasks ORDER BY id DESC LIMIT 1")
    ).fetchone()
    if last_id:
        last_num = int(last_id[0].split("_")[1])
        new_id = f"tsk_{str(last_num + 1).zfill(3)}"
    else:
        new_id = "tsk_001"

    # =========================
    # Insert Task
    # =========================
    db.execute(
        text("""
            INSERT INTO tasks (
                id, project_id, milestone_id, title, description,
                assigned_to, status, priority, estimated_hours, logged_hours,
                due_date, tags
            ) VALUES (
                :id, :project_id, :milestone_id, :title, :description,
                :assigned_to, :status, :priority, :estimated_hours, 0,
                :due_date, COALESCE(CAST(:tags AS text[]), ARRAY[]::text[])
            )
        """),
        {
            "id": new_id,
            "project_id": body.projectId,
            "milestone_id": body.milestoneId,
            "title": body.title,
            "description": body.description if body.description is not None else "",
            "assigned_to": body.assignedTo,
            "status": body.status,
            "priority": body.priority,
            "estimated_hours": body.estimatedHours if body.estimatedHours is not None else 0,
            "due_date": body.dueDate,
            # psycopg2 can't infer element type for empty list; pass None → COALESCE → []
            "tags": body.tags if body.tags else None,
        },
    )
    db.commit()

    return CreateTaskResponse(
        id=new_id,
        projectId=body.projectId,
        milestoneId=body.milestoneId,
        title=body.title,
        description=body.description if body.description is not None else "",
        assignedTo=body.assignedTo,
        status=body.status,
        priority=body.priority,
        estimatedHours=body.estimatedHours if body.estimatedHours is not None else 0,
        loggedHours=0,
        dueDate=body.dueDate,
        tags=body.tags,
    )

"""
Task Update API endpoint.

PATCH /api/tasks/{id} — Partial update of a task's fields.
"""

from datetime import date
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

class UpdateTaskRequest(BaseModel):
    title: str | None = None
    description: str | None = None
    assignedTo: str | None = None
    status: str | None = None
    priority: str | None = None
    estimatedHours: int | None = None
    dueDate: str | None = None
    tags: list[str] | None = None
    addToProject: bool = False


class UpdateTaskResponse(BaseModel):
    id: str
    title: str
    status: str
    priority: str
    updatedAt: str


# =========================
# Endpoint
# =========================

@router.patch(
    "/{task_id}",
    response_model=UpdateTaskResponse,
    summary="Update a task",
    description="Partially update a task. Only provided fields are changed.",
    openapi_extra={"x-user-stories": "Story 1.6 - Task Creation Restricted to Approved Scope, Story 2.1 - Effort Estimation and Capacity Monitoring, Story 3.3 - Client Data Isolation"},
)
def update_task(
    task_id: str,
    body: UpdateTaskRequest,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> UpdateTaskResponse:
    """
    Partially update a task by ID.

    Access control:
    - agency_owner, ops_admin: any task
    - project_manager: tasks in their managed projects
    - team_member: tasks assigned to them
    - client: forbidden

    Validations:
    - Task must exist (404)
    - If assignedTo provided: must be a team member of the project (400)
    """
    role = current_user["role"]
    user_id = current_user["user_id"]

    # =========================
    # Fetch Task
    # =========================
    task_row = db.execute(
        text("SELECT id, project_id, assigned_to, title, status, priority FROM tasks WHERE id = :tid"),
        {"tid": task_id},
    ).fetchone()

    if not task_row:
        raise HTTPException(status_code=404, detail="Task not found")

    (tid, project_id, assigned_to, current_title, current_status, current_priority) = task_row

    # =========================
    # RBAC
    # =========================
    if role == "client":
        raise HTTPException(
            status_code=403,
            detail="You can only update tasks assigned to you or in your managed projects",
        )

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

        if not has_access:
            raise HTTPException(
                status_code=403,
                detail="You can only update tasks assigned to you or in your managed projects",
            )

    # =========================
    # Validate New Assignee
    # =========================
    if body.assignedTo is not None:
        member_row = db.execute(
            text("""
                SELECT 1 FROM project_team_members
                WHERE project_id = :pid AND user_id = :uid
            """),
            {"pid": project_id, "uid": body.assignedTo},
        ).fetchone()
        if not member_row:
            if body.addToProject:
                # Add the user to the project team
                db.execute(
                    text("""
                        INSERT INTO project_team_members (project_id, user_id)
                        VALUES (:pid, :uid)
                    """),
                    {"pid": project_id, "uid": body.assignedTo},
                )
            else:
                raise HTTPException(
                    status_code=400,
                    detail="New assignee is not a team member on this project",
                )

    # =========================
    # Build Dynamic SET Clause
    # =========================
    set_clauses: list[str] = []
    params: dict = {"task_id": task_id}

    if body.title is not None:
        set_clauses.append("title = :title")
        params["title"] = body.title

    if body.description is not None:
        set_clauses.append("description = :description")
        params["description"] = body.description

    if body.assignedTo is not None:
        set_clauses.append("assigned_to = :assigned_to")
        params["assigned_to"] = body.assignedTo

    if body.status is not None:
        set_clauses.append("status = :status")
        params["status"] = body.status
        # Set completed_at when status changes to done
        if body.status == "done":
            set_clauses.append("completed_at = NOW()")
        # Clear completed_at if status changes away from done
        elif current_status == "done":
            set_clauses.append("completed_at = NULL")

    if body.priority is not None:
        set_clauses.append("priority = :priority")
        params["priority"] = body.priority

    if body.estimatedHours is not None:
        set_clauses.append("estimated_hours = :estimated_hours")
        params["estimated_hours"] = body.estimatedHours

    if body.dueDate is not None:
        set_clauses.append("due_date = :due_date")
        params["due_date"] = body.dueDate

    if body.tags is not None:
        if body.tags:
            set_clauses.append("tags = :tags")
            params["tags"] = body.tags
        else:
            # psycopg2 can't infer type of empty list; use literal for empty array
            set_clauses.append("tags = ARRAY[]::text[]")

    if not set_clauses:
        # Nothing to update — return current values
        return UpdateTaskResponse(
            id=tid,
            title=current_title,
            status=current_status,
            priority=current_priority,
            updatedAt=date.today().isoformat(),
        )

    # =========================
    # Execute Update
    # =========================
    sql = f"""
        UPDATE tasks
        SET {", ".join(set_clauses)}
        WHERE id = :task_id
        RETURNING id, title, status, priority
    """
    updated_row = db.execute(text(sql), params).fetchone()
    db.commit()

    return UpdateTaskResponse(
        id=updated_row[0],
        title=updated_row[1],
        status=updated_row[2],
        priority=updated_row[3],
        updatedAt=date.today().isoformat(),
    )

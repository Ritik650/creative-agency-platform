"""
Task Delete API endpoint.

DELETE /api/tasks/{id} — Delete a task if it has no timesheet entries.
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

class DeleteTaskResponse(BaseModel):
    message: str


# =========================
# Endpoint
# =========================

@router.delete(
    "/{task_id}",
    response_model=DeleteTaskResponse,
    summary="Delete a task",
    description="Delete a task. Only allowed if no timesheet entries exist for it.",
    openapi_extra={"x-user-stories": "Story 1.6 - Task Creation Restricted to Approved Scope, Story 3.3 - Client Data Isolation"},
)
def delete_task(
    task_id: str,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> DeleteTaskResponse:
    """
    Delete a task by ID.

    Access control:
    - agency_owner, ops_admin: can delete any task
    - project_manager: can only delete tasks in their managed projects
    - team_member, client: forbidden

    Validations:
    - Task must exist (404)
    - Task must have no timesheet entries (400)
    """
    role = current_user["role"]
    user_id = current_user["user_id"]

    # =========================
    # RBAC — team_member / client forbidden
    # =========================
    if role in ("team_member", "client"):
        raise HTTPException(
            status_code=403,
            detail="Only project managers and admins can delete tasks",
        )

    # =========================
    # Fetch Task
    # =========================
    task_row = db.execute(
        text("SELECT id, project_id FROM tasks WHERE id = :tid"),
        {"tid": task_id},
    ).fetchone()

    if not task_row:
        raise HTTPException(status_code=404, detail="Task not found")

    _, project_id = task_row

    # =========================
    # RBAC — project_manager scope
    # =========================
    if role == "project_manager":
        managed = db.execute(
            text("SELECT 1 FROM projects WHERE id = :pid AND project_manager_id = :uid"),
            {"pid": project_id, "uid": user_id},
        ).fetchone()
        if not managed:
            raise HTTPException(
                status_code=403,
                detail="Only project managers and admins can delete tasks",
            )

    # =========================
    # Guard: no timesheet entries
    # =========================
    ts_count = db.execute(
        text("SELECT COUNT(*) FROM timesheet_entries WHERE task_id = :tid"),
        {"tid": task_id},
    ).scalar()

    if ts_count > 0:
        raise HTTPException(
            status_code=400,
            detail="Cannot delete task with timesheet entries. Mark as cancelled instead.",
        )

    # =========================
    # Delete
    # =========================
    db.execute(text("DELETE FROM tasks WHERE id = :tid"), {"tid": task_id})
    db.commit()

    return DeleteTaskResponse(message="Task deleted successfully")

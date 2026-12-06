"""
Task Activity API endpoint.

GET /api/tasks/{task_id}/activity — Get activity log for a specific task
"""

from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.db.dependencies import get_db

router = APIRouter()


class TaskActivityItem(BaseModel):
    id: str
    projectId: str
    userId: str
    userName: str
    type: str
    description: str
    metadata: Optional[dict] = None
    timestamp: str


class TaskActivityResponse(BaseModel):
    activities: list[TaskActivityItem]


def _check_task_access(
    task_id: str,
    user_id: str,
    role: str,
    db: Session,
) -> str:
    task_row = db.execute(
        text("SELECT id, project_id, assigned_to FROM tasks WHERE id = :tid"),
        {"tid": task_id},
    ).fetchone()

    if not task_row:
        raise HTTPException(status_code=404, detail="Task not found")

    project_id = task_row[1]
    assigned_to = task_row[2]

    if role in ("agency_owner", "ops_admin"):
        return project_id

    has_access = False

    if role == "project_manager":
        result = db.execute(
            text(
                "SELECT 1 FROM projects WHERE id = :pid AND project_manager_id = :uid"
            ),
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
        raise HTTPException(
            status_code=403, detail="You don't have access to this task"
        )

    return project_id


@router.get(
    "/{task_id}/activity",
    response_model=TaskActivityResponse,
    summary="Get task activity",
    description="Get all activity log entries for a specific task, ordered by timestamp descending.",
    openapi_extra={
        "x-user-stories": "Story 1.4 - Centralized Project Brief Documentation, Story 3.3 - Client Data Isolation"
    },
)
def get_task_activity(
    task_id: str,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> TaskActivityResponse:
    role = current_user["role"]
    user_id = current_user["user_id"]

    _check_task_access(task_id, user_id, role, db)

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
            WHERE al.metadata->>'taskId' = :task_id
               OR al.metadata->>'task_id' = :task_id
            ORDER BY al.timestamp DESC
        """),
        {"task_id": task_id},
    ).fetchall()

    activities = [
        TaskActivityItem(
            id=r[0],
            projectId=r[1],
            userId=r[2],
            userName=r[3],
            type=r[4],
            description=r[5],
            metadata=r[6] if r[6] else None,
            timestamp=r[7].isoformat() if r[7] else "",
        )
        for r in rows
    ]

    return TaskActivityResponse(activities=activities)

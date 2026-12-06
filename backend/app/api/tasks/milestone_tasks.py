"""
Milestone Tasks API endpoint.

GET /api/tasks/{task_id}/milestone-tasks — Get all tasks in the same milestone as the given task
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.db.dependencies import get_db

router = APIRouter()


class MilestoneTaskItem(BaseModel):
    id: str
    title: str
    status: str


class MilestoneTasksResponse(BaseModel):
    milestoneId: str
    milestoneTitle: str
    tasks: list[MilestoneTaskItem]
    completedCount: int
    totalCount: int
    completionPercent: int


def _check_task_access(
    task_id: str,
    user_id: str,
    role: str,
    db: Session,
) -> tuple[str, str, str]:
    task_row = db.execute(
        text(
            "SELECT id, project_id, milestone_id, assigned_to FROM tasks WHERE id = :tid"
        ),
        {"tid": task_id},
    ).fetchone()

    if not task_row:
        raise HTTPException(status_code=404, detail="Task not found")

    project_id = task_row[1]
    milestone_id = task_row[2]
    assigned_to = task_row[3]

    if role in ("agency_owner", "ops_admin"):
        return project_id, milestone_id, assigned_to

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

    return project_id, milestone_id, assigned_to


@router.get(
    "/{task_id}/milestone-tasks",
    response_model=MilestoneTasksResponse,
    summary="Get milestone tasks",
    description="Get all tasks in the same milestone as the given task, including completion statistics.",
    openapi_extra={
        "x-user-stories": "Story 1.3 - Automated Milestone Status Tracking, Story 3.3 - Client Data Isolation"
    },
)
def get_milestone_tasks(
    task_id: str,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> MilestoneTasksResponse:
    role = current_user["role"]
    user_id = current_user["user_id"]

    project_id, milestone_id, _ = _check_task_access(task_id, user_id, role, db)

    milestone_row = db.execute(
        text("SELECT id, title FROM milestones WHERE id = :mid"),
        {"mid": milestone_id},
    ).fetchone()

    milestone_title = milestone_row[1] if milestone_row else ""

    task_rows = db.execute(
        text("""
            SELECT id, title, status
            FROM tasks
            WHERE milestone_id = :mid AND project_id = :pid
            ORDER BY title ASC
        """),
        {"mid": milestone_id, "pid": project_id},
    ).fetchall()

    tasks = [
        MilestoneTaskItem(
            id=r[0],
            title=r[1],
            status=r[2],
        )
        for r in task_rows
    ]

    total_count = len(tasks)
    completed_count = sum(1 for t in tasks if t.status == "done")
    completion_percent = (
        round((completed_count / total_count) * 100) if total_count > 0 else 0
    )

    return MilestoneTasksResponse(
        milestoneId=milestone_id,
        milestoneTitle=milestone_title,
        tasks=tasks,
        completedCount=completed_count,
        totalCount=total_count,
        completionPercent=completion_percent,
    )

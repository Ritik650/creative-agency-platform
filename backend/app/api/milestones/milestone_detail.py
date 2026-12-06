"""
Milestone detail API endpoint.

GET /api/milestones/{milestone_id} - Get milestone details with tasks.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.db.dependencies import get_db

router = APIRouter()


class TaskItem(BaseModel):
    id: str
    title: str
    description: str
    assignedTo: str
    assignedToName: str
    status: str
    priority: str
    dueDate: str
    completedAt: str | None


class ProjectInfo(BaseModel):
    id: str
    name: str
    status: str


class MilestoneDetailResponse(BaseModel):
    id: str
    projectId: str
    project: ProjectInfo
    title: str
    description: str
    dueDate: str
    status: str
    order: int
    tasks: list[TaskItem]
    totalTasks: int
    completedTasks: int


@router.get(
    "/{milestone_id}",
    response_model=MilestoneDetailResponse,
    summary="Get milestone details",
    description="Get a single milestone with its tasks and project info.",
    openapi_extra={
        "x-user-stories": "Story 1.3 - Automated Milestone Status Tracking, Story 3.3 - Client Data Isolation"
    },
)
def get_milestone_detail(
    milestone_id: str,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> MilestoneDetailResponse:
    role = current_user["role"]
    user_id = current_user["user_id"]

    milestone_result = db.execute(
        text("""
            SELECT m.id, m.project_id, m.title, m.description, m.due_date, m.status, m."order",
                   p.id AS project_id_val, p.name AS project_name, p.status AS project_status
            FROM milestones m
            JOIN projects p ON m.project_id = p.id
            WHERE m.id = :mid
        """),
        {"mid": milestone_id},
    )
    milestone_row = milestone_result.fetchone()

    if not milestone_row:
        raise HTTPException(status_code=404, detail="Milestone not found")

    project_id = milestone_row[1]

    if role not in ["agency_owner", "ops_admin"]:
        if role == "project_manager":
            access_result = db.execute(
                text("SELECT project_manager_id FROM projects WHERE id = :pid"),
                {"pid": project_id},
            )
            access_row = access_result.fetchone()
            if not access_row or access_row[0] != user_id:
                raise HTTPException(status_code=403, detail="Access denied")
        elif role == "team_member":
            access_result = db.execute(
                text(
                    "SELECT 1 FROM project_team_members WHERE project_id = :pid AND user_id = :uid"
                ),
                {"pid": project_id, "uid": user_id},
            )
            if not access_result.fetchone():
                raise HTTPException(status_code=403, detail="Access denied")
        elif role == "client":
            access_result = db.execute(
                text(
                    "SELECT 1 FROM clients WHERE id = (SELECT client_id FROM projects WHERE id = :pid) AND user_id = :uid"
                ),
                {"pid": project_id, "uid": user_id},
            )
            if not access_result.fetchone():
                raise HTTPException(status_code=403, detail="Access denied")

    tasks_result = db.execute(
        text("""
            SELECT t.id, t.title, t.description, t.assigned_to, u.name AS assigned_name,
                   t.status, t.priority, t.due_date, t.completed_at
            FROM tasks t
            LEFT JOIN users u ON t.assigned_to = u.id
            WHERE t.milestone_id = :mid
            ORDER BY t.status, t.due_date
        """),
        {"mid": milestone_id},
    )
    tasks_rows = tasks_result.fetchall()

    tasks = [
        TaskItem(
            id=r[0],
            title=r[1],
            description=r[2] or "",
            assignedTo=r[3],
            assignedToName=r[4] or "Unassigned",
            status=r[5],
            priority=r[6],
            dueDate=r[7].isoformat() if r[7] else "",
            completedAt=r[8].isoformat() if r[8] else None,
        )
        for r in tasks_rows
    ]

    completed_count = sum(1 for t in tasks if t.status == "done")

    return MilestoneDetailResponse(
        id=milestone_row[0],
        projectId=milestone_row[1],
        project=ProjectInfo(
            id=milestone_row[7],
            name=milestone_row[8],
            status=milestone_row[9],
        ),
        title=milestone_row[2],
        description=milestone_row[3],
        dueDate=milestone_row[4].isoformat(),
        status=milestone_row[5],
        order=milestone_row[6],
        tasks=tasks,
        totalTasks=len(tasks),
        completedTasks=completed_count,
    )

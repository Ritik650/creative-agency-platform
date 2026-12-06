"""
Team Member Tasks API endpoint.

This module provides the endpoint for getting all tasks assigned to
a specific team member.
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


class TaskItem(BaseModel):
    id: str
    projectId: str
    milestoneId: str
    title: str
    description: str
    assignedTo: str
    status: str
    priority: str
    estimatedHours: int
    loggedHours: int
    dueDate: str | None
    tags: list[str]


class MemberTasksResponse(BaseModel):
    tasks: list[TaskItem]


# =========================
# Endpoint
# =========================


@router.get(
    "/members/{member_id}/tasks",
    response_model=MemberTasksResponse,
    summary="Get all tasks for a team member",
    description="Get all tasks assigned to a specific team member. Restricted to agency_owner and ops_admin.",
    openapi_extra={"x-user-stories": ["Story 2.1 - Effort Estimation and Capacity Monitoring", "Story 3.3 - Client Data Isolation"]},
)
def get_member_tasks(
    member_id: str,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> MemberTasksResponse:
    role = current_user["role"]

    # =========================
    # Access Control
    # =========================
    if role not in ["agency_owner", "ops_admin"]:
        raise HTTPException(
            status_code=403,
            detail="You don't have access to this resource",
        )

    # =========================
    # Verify member exists
    # =========================
    member_check = db.execute(
        text("SELECT id FROM users WHERE id = :member_id"),
        {"member_id": member_id},
    )
    if not member_check.fetchone():
        raise HTTPException(status_code=404, detail="Member not found")

    # =========================
    # Fetch tasks
    # =========================
    tasks_result = db.execute(
        text("""
            SELECT t.id, t.project_id, t.milestone_id, t.title, t.description,
                   t.assigned_to, t.status, t.priority, t.estimated_hours,
                   t.logged_hours, t.due_date, t.tags
            FROM tasks t
            WHERE t.assigned_to = :member_id
            ORDER BY
                CASE t.priority
                    WHEN 'urgent' THEN 1
                    WHEN 'high' THEN 2
                    WHEN 'medium' THEN 3
                    WHEN 'low' THEN 4
                    ELSE 5
                END,
                t.due_date ASC NULLS LAST,
                t.title
        """),
        {"member_id": member_id},
    )
    task_rows = tasks_result.fetchall()

    # =========================
    # Build response
    # =========================
    tasks = []
    for row in task_rows:
        tags = row[11] if row[11] else []
        tasks.append(
            TaskItem(
                id=row[0],
                projectId=row[1],
                milestoneId=row[2],
                title=row[3],
                description=row[4],
                assignedTo=row[5],
                status=row[6],
                priority=row[7],
                estimatedHours=row[8],
                loggedHours=row[9],
                dueDate=row[10].isoformat() if row[10] else None,
                tags=list(tags),
            )
        )

    return MemberTasksResponse(tasks=tasks)

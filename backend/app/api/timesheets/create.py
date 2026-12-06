"""
Create timesheet API endpoint.

POST /api/timesheets — Create a new timesheet entry for a project.
"""

import uuid
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.db.dependencies import get_db

router = APIRouter()


class CreateTimesheetRequest(BaseModel):
    projectId: str
    taskId: str
    date: str
    hours: float
    description: str
    billable: bool


class TimesheetResponse(BaseModel):
    id: str
    userId: str
    taskId: str
    projectId: str
    date: str
    hours: float
    description: str
    billable: bool
    status: str


@router.post(
    "/",
    response_model=TimesheetResponse,
    summary="Create timesheet entry",
    description="Create a new timesheet entry for a project. Entry starts in 'draft' status.",
    openapi_extra={
        "x-user-stories": "Story 2.1 - Effort Estimation and Capacity Monitoring"
    },
)
def create_timesheet(
    data: CreateTimesheetRequest,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> TimesheetResponse:
    role = current_user["role"]
    user_id = current_user["user_id"]

    project_row = db.execute(
        text("SELECT id FROM projects WHERE id = :pid"),
        {"pid": data.projectId},
    ).fetchone()

    if not project_row:
        raise HTTPException(status_code=404, detail="Project not found")

    if role not in ("agency_owner", "ops_admin"):
        has_access = False

        if role == "project_manager":
            has_access = (
                db.execute(
                    text(
                        "SELECT 1 FROM projects WHERE id = :pid AND project_manager_id = :uid"
                    ),
                    {"pid": data.projectId, "uid": user_id},
                ).fetchone()
                is not None
            )

        elif role == "team_member":
            has_access = (
                db.execute(
                    text(
                        "SELECT 1 FROM project_team_members WHERE project_id = :pid AND user_id = :uid"
                    ),
                    {"pid": data.projectId, "uid": user_id},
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
                    {"pid": data.projectId, "uid": user_id},
                ).fetchone()
                is not None
            )

        if not has_access:
            raise HTTPException(
                status_code=403, detail="You don't have access to this project"
            )

    task_row = db.execute(
        text(
            "SELECT id, milestone_id FROM tasks WHERE id = :tid AND project_id = :pid"
        ),
        {"tid": data.taskId, "pid": data.projectId},
    ).fetchone()

    if not task_row:
        raise HTTPException(status_code=404, detail="Task not found in this project")

    if data.hours <= 0:
        raise HTTPException(status_code=400, detail="Hours must be greater than 0")

    timesheet_id = f"tse_{uuid.uuid4().hex[:8]}"

    db.execute(
        text("""
            INSERT INTO timesheet_entries 
            (id, user_id, task_id, project_id, date, hours, description, billable, status)
            VALUES (:id, :user_id, :task_id, :project_id, :date, :hours, :description, :billable, 'draft')
        """),
        {
            "id": timesheet_id,
            "user_id": user_id,
            "task_id": data.taskId,
            "project_id": data.projectId,
            "date": data.date,
            "hours": data.hours,
            "description": data.description,
            "billable": data.billable,
        },
    )

    db.execute(
        text(
            "UPDATE tasks SET logged_hours = COALESCE(logged_hours, 0) + :hours WHERE id = :tid"
        ),
        {"hours": data.hours, "tid": data.taskId},
    )

    db.commit()

    return TimesheetResponse(
        id=timesheet_id,
        userId=user_id,
        taskId=data.taskId,
        projectId=data.projectId,
        date=data.date,
        hours=data.hours,
        description=data.description,
        billable=data.billable,
        status="draft",
    )

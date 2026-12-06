"""
Create Milestone API endpoint.

POST /api/milestones — Create a new milestone for a project.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, field_validator
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.db.dependencies import get_db

router = APIRouter()


class CreateMilestoneRequest(BaseModel):
    projectId: str
    title: str
    description: str | None = None
    dueDate: str
    status: str = "pending"
    order: int

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str) -> str:
        valid_statuses = ["pending", "in_progress", "completed", "overdue"]
        if v not in valid_statuses:
            raise ValueError(f"Status must be one of: {', '.join(valid_statuses)}")
        return v

    @field_validator("order")
    @classmethod
    def validate_order(cls, v: int) -> int:
        if v < 1:
            raise ValueError("Order must be a positive number")
        return v


class CreateMilestoneResponse(BaseModel):
    id: str
    projectId: str
    title: str
    description: str | None
    dueDate: str
    status: str
    order: int


@router.post(
    "/",
    response_model=CreateMilestoneResponse,
    status_code=201,
    summary="Create a milestone",
    description="Create a new milestone for a project. Requires agency_owner, ops_admin, or project_manager role.",
    openapi_extra={"x-user-stories": "Story 1.3 - Automated Milestone Status Tracking"},
)
def create_milestone(
    body: CreateMilestoneRequest,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> CreateMilestoneResponse:
    role = current_user["role"]
    user_id = current_user["user_id"]

    if role not in ("agency_owner", "ops_admin", "project_manager"):
        raise HTTPException(
            status_code=403,
            detail="Only agency owners, ops admins, and project managers can create milestones",
        )

    project_row = db.execute(
        text("SELECT id FROM projects WHERE id = :pid"),
        {"pid": body.projectId},
    ).fetchone()

    if not project_row:
        raise HTTPException(status_code=404, detail="Project not found")

    if role == "project_manager":
        pm_check = db.execute(
            text(
                "SELECT 1 FROM projects WHERE id = :pid AND project_manager_id = :uid"
            ),
            {"pid": body.projectId, "uid": user_id},
        ).fetchone()
        if not pm_check:
            raise HTTPException(
                status_code=403,
                detail="You don't have permission to create milestones in this project",
            )

    last_id = db.execute(
        text("SELECT id FROM milestones ORDER BY id DESC LIMIT 1")
    ).fetchone()
    if last_id:
        last_num = int(last_id[0].split("_")[1])
        new_id = f"ms_{str(last_num + 1).zfill(3)}"
    else:
        new_id = "ms_001"

    db.execute(
        text("""
            INSERT INTO milestones (id, project_id, title, description, due_date, status, "order")
            VALUES (:id, :project_id, :title, :description, :due_date, :status, :order)
        """),
        {
            "id": new_id,
            "project_id": body.projectId,
            "title": body.title,
            "description": body.description if body.description else "",
            "due_date": body.dueDate,
            "status": body.status,
            "order": body.order,
        },
    )
    db.commit()

    return CreateMilestoneResponse(
        id=new_id,
        projectId=body.projectId,
        title=body.title,
        description=body.description if body.description else "",
        dueDate=body.dueDate,
        status=body.status,
        order=body.order,
    )

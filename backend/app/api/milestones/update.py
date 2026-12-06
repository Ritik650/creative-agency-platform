"""
Update Milestone API endpoint.

PATCH /api/milestones/{milestone_id} — Partial update of a milestone's fields.
"""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, field_validator
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.db.dependencies import get_db

router = APIRouter()


class UpdateMilestoneRequest(BaseModel):
    projectId: str | None = None
    title: str | None = None
    description: str | None = None
    dueDate: str | None = None
    status: str | None = None
    order: int | None = None

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str | None) -> str | None:
        if v is None:
            return v
        valid_statuses = ["pending", "in_progress", "completed", "overdue"]
        if v not in valid_statuses:
            raise ValueError(f"Status must be one of: {', '.join(valid_statuses)}")
        return v

    @field_validator("order")
    @classmethod
    def validate_order(cls, v: int | None) -> int | None:
        if v is not None and v < 1:
            raise ValueError("Order must be a positive number")
        return v


class UpdateMilestoneResponse(BaseModel):
    id: str
    projectId: str
    title: str
    description: str | None
    dueDate: str
    status: str
    order: int
    updatedAt: str


@router.patch(
    "/{milestone_id}",
    response_model=UpdateMilestoneResponse,
    summary="Update a milestone",
    description="Partially update a milestone. Only provided fields are changed.",
    openapi_extra={"x-user-stories": "Story 1.3 - Automated Milestone Status Tracking"},
)
def update_milestone(
    milestone_id: str,
    body: UpdateMilestoneRequest,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> UpdateMilestoneResponse:
    role = current_user["role"]
    user_id = current_user["user_id"]

    milestone_row = db.execute(
        text("""
            SELECT id, project_id, title, description, due_date, status, "order"
            FROM milestones WHERE id = :mid
        """),
        {"mid": milestone_id},
    ).fetchone()

    if not milestone_row:
        raise HTTPException(status_code=404, detail="Milestone not found")

    (
        mid,
        current_project_id,
        current_title,
        current_description,
        current_due_date,
        current_status,
        current_order,
    ) = milestone_row

    if role not in ("agency_owner", "ops_admin", "project_manager"):
        raise HTTPException(
            status_code=403,
            detail="Only agency owners, ops admins, and project managers can update milestones",
        )

    if role == "project_manager":
        pm_check = db.execute(
            text(
                "SELECT 1 FROM projects WHERE id = :pid AND project_manager_id = :uid"
            ),
            {"pid": current_project_id, "uid": user_id},
        ).fetchone()
        if not pm_check:
            raise HTTPException(
                status_code=403,
                detail="You don't have permission to update milestones in this project",
            )

    new_project_id = body.projectId if body.projectId else current_project_id
    if body.projectId and body.projectId != current_project_id:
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
                    detail="You don't have permission to move milestones to this project",
                )

    set_clauses: list[str] = []
    params: dict = {"milestone_id": milestone_id}

    if body.projectId is not None:
        set_clauses.append("project_id = :project_id")
        params["project_id"] = body.projectId

    if body.title is not None:
        set_clauses.append("title = :title")
        params["title"] = body.title

    if body.description is not None:
        set_clauses.append("description = :description")
        params["description"] = body.description

    if body.dueDate is not None:
        set_clauses.append("due_date = :due_date")
        params["due_date"] = body.dueDate

    if body.status is not None:
        set_clauses.append("status = :status")
        params["status"] = body.status

    if body.order is not None:
        set_clauses.append('"order" = :order')
        params["order"] = body.order

    if not set_clauses:
        return UpdateMilestoneResponse(
            id=mid,
            projectId=current_project_id,
            title=current_title,
            description=current_description,
            dueDate=current_due_date.isoformat(),
            status=current_status,
            order=current_order,
            updatedAt=date.today().isoformat(),
        )

    sql = f"""
        UPDATE milestones
        SET {", ".join(set_clauses)}
        WHERE id = :milestone_id
        RETURNING id, project_id, title, description, due_date, status, "order"
    """
    updated_row = db.execute(text(sql), params).fetchone()
    db.commit()

    return UpdateMilestoneResponse(
        id=updated_row[0],
        projectId=updated_row[1],
        title=updated_row[2],
        description=updated_row[3],
        dueDate=updated_row[4].isoformat(),
        status=updated_row[5],
        order=updated_row[6],
        updatedAt=date.today().isoformat(),
    )

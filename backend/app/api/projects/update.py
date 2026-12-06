"""
Project Update API endpoint.

PATCH /api/projects/{id} — Partial update of a project's fields.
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


class UpdateProjectRequest(BaseModel):
    name: str | None = None
    description: str | None = None
    clientId: str | None = None
    projectManagerId: str | None = None
    teamMemberIds: list[str] | None = None
    status: str | None = None
    priority: str | None = None
    startDate: str | None = None
    endDate: str | None = None
    totalBudget: float | None = None
    currency: str | None = None
    tags: list[str] | None = None


class UpdateProjectResponse(BaseModel):
    id: str
    name: str
    status: str
    priority: str
    updatedAt: str


# =========================
# Endpoint
# =========================


@router.patch(
    "/{project_id}",
    response_model=UpdateProjectResponse,
    summary="Update a project",
    description="Partially update a project. Only provided fields are changed.",
    openapi_extra={"x-user-stories": "Story 1.1 - Structured Project Creation, Story 3.3 - Client Data Isolation"},
)
def update_project(
    project_id: str,
    body: UpdateProjectRequest,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> UpdateProjectResponse:
    """
    Partially update a project by ID.

    Access control:
    - agency_owner, ops_admin: any project
    - project_manager: projects they manage
    - team_member, client: forbidden

    Validations:
    - Project must exist (404)
    - If projectManagerId provided: must be a valid project_manager user
    - If clientId provided: must be a valid client
    """
    role = current_user["role"]
    user_id = current_user["user_id"]

    # =========================
    # Fetch Project
    # =========================
    project_row = db.execute(
        text(
            "SELECT id, project_manager_id, name, status, priority FROM projects WHERE id = :pid"
        ),
        {"pid": project_id},
    ).fetchone()

    if not project_row:
        raise HTTPException(status_code=404, detail="Project not found")

    (pid, current_pm_id, current_name, current_status, current_priority) = project_row

    # =========================
    # RBAC
    # =========================
    if role in ["team_member", "client"]:
        raise HTTPException(
            status_code=403,
            detail="You do not have permission to update projects",
        )

    if role == "project_manager":
        if current_pm_id != user_id:
            raise HTTPException(
                status_code=403,
                detail="You can only update projects you manage",
            )

    # =========================
    # Validate projectManagerId
    # =========================
    if body.projectManagerId is not None:
        pm_row = db.execute(
            text("SELECT id, role FROM users WHERE id = :uid"),
            {"uid": body.projectManagerId},
        ).fetchone()
        if not pm_row:
            raise HTTPException(status_code=400, detail="Project manager not found")
        if pm_row[1] != "project_manager":
            raise HTTPException(status_code=400, detail="User is not a project manager")

    # =========================
    # Validate clientId
    # =========================
    if body.clientId is not None:
        client_row = db.execute(
            text("SELECT id FROM clients WHERE id = :cid"),
            {"cid": body.clientId},
        ).fetchone()
        if not client_row:
            raise HTTPException(status_code=400, detail="Client not found")

    # =========================
    # Build Dynamic SET Clause
    # =========================
    set_clauses: list[str] = []
    params: dict = {"project_id": project_id}

    if body.name is not None:
        set_clauses.append("name = :name")
        params["name"] = body.name

    if body.description is not None:
        set_clauses.append("description = :description")
        params["description"] = body.description

    if body.clientId is not None:
        set_clauses.append("client_id = :client_id")
        params["client_id"] = body.clientId

    if body.projectManagerId is not None:
        set_clauses.append("project_manager_id = :project_manager_id")
        params["project_manager_id"] = body.projectManagerId

    if body.status is not None:
        set_clauses.append("status = :status")
        params["status"] = body.status

    if body.priority is not None:
        set_clauses.append("priority = :priority")
        params["priority"] = body.priority

    if body.startDate is not None:
        set_clauses.append("start_date = :start_date")
        params["start_date"] = body.startDate

    if body.endDate is not None:
        set_clauses.append("end_date = :end_date")
        params["end_date"] = body.endDate

    if body.totalBudget is not None:
        set_clauses.append("total_budget = :total_budget")
        params["total_budget"] = body.totalBudget

    if body.currency is not None:
        set_clauses.append("currency = :currency")
        params["currency"] = body.currency

    if body.tags is not None:
        if body.tags:
            set_clauses.append("tags = :tags")
            params["tags"] = body.tags
        else:
            set_clauses.append("tags = ARRAY[]::text[]")

    if not set_clauses:
        return UpdateProjectResponse(
            id=pid,
            name=current_name,
            status=current_status,
            priority=current_priority,
            updatedAt=date.today().isoformat(),
        )

    # =========================
    # Execute Update
    # =========================
    sql = f"""
        UPDATE projects
        SET {", ".join(set_clauses)}
        WHERE id = :project_id
        RETURNING id, name, status, priority
    """
    updated_row = db.execute(text(sql), params).fetchone()
    db.commit()

    # =========================
    # Update Team Members
    # =========================
    if body.teamMemberIds is not None:
        db.execute(
            text("DELETE FROM project_team_members WHERE project_id = :pid"),
            {"pid": project_id},
        )
        for member_id in body.teamMemberIds:
            db.execute(
                text("""
                    INSERT INTO project_team_members (project_id, user_id)
                    VALUES (:pid, :uid)
                """),
                {"pid": project_id, "uid": member_id},
            )
        db.commit()

    return UpdateProjectResponse(
        id=updated_row[0],
        name=updated_row[1],
        status=updated_row[2],
        priority=updated_row[3],
        updatedAt=date.today().isoformat(),
    )

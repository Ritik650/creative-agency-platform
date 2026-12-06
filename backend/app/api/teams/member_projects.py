"""
Team Member Projects API endpoint.

This module provides the endpoint for getting all projects a specific
team member is assigned to (as team member or project manager).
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


class MemberProjectItem(BaseModel):
    id: str
    name: str
    status: str
    startDate: str | None
    endDate: str | None
    role: str  # "pm" or "member"
    taskCount: int
    doneTaskCount: int


class MemberProjectsResponse(BaseModel):
    projects: list[MemberProjectItem]


# =========================
# Endpoint
# =========================


@router.get(
    "/members/{member_id}/projects",
    response_model=MemberProjectsResponse,
    summary="Get all projects for a team member",
    description="Get all projects a specific team member is assigned to (as team member or PM). Restricted to agency_owner and ops_admin.",
    openapi_extra={"x-user-stories": ["Story 1.2 - Project Retrieval and Filtering", "Story 2.1 - Effort Estimation and Capacity Monitoring", "Story 3.3 - Client Data Isolation"]},
)
def get_member_projects(
    member_id: str,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> MemberProjectsResponse:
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
    # Fetch projects as team member
    # =========================
    member_projects_result = db.execute(
        text("""
            SELECT p.id, p.name, p.status, p.start_date, p.end_date
            FROM projects p
            JOIN project_team_members ptm ON p.id = ptm.project_id
            WHERE ptm.user_id = :member_id
        """),
        {"member_id": member_id},
    )
    project_map = {}
    for row in member_projects_result.fetchall():
        proj_id = row[0]
        project_map[proj_id] = {
            "id": proj_id,
            "name": row[1],
            "status": row[2],
            "startDate": row[3].isoformat() if row[3] else None,
            "endDate": row[4].isoformat() if row[4] else None,
            "role": "member",
        }

    # =========================
    # Fetch projects as project manager
    # =========================
    pm_projects_result = db.execute(
        text("""
            SELECT id, name, status, start_date, end_date
            FROM projects
            WHERE project_manager_id = :member_id
        """),
        {"member_id": member_id},
    )
    for row in pm_projects_result.fetchall():
        proj_id = row[0]
        project_map[proj_id] = {
            "id": proj_id,
            "name": row[1],
            "status": row[2],
            "startDate": row[3].isoformat() if row[3] else None,
            "endDate": row[4].isoformat() if row[4] else None,
            "role": "pm",
        }

    # =========================
    # Fetch task counts per project
    # =========================
    task_counts = {}
    if project_map:
        project_ids = list(project_map.keys())
        placeholders = ", ".join(f":pid_{i}" for i in range(len(project_ids)))
        params = {f"pid_{i}": pid for i, pid in enumerate(project_ids)}
        params["member_id"] = member_id

        project_tasks_result = db.execute(
            text(f"""
                SELECT
                    project_id,
                    COUNT(*) AS total,
                    SUM(CASE WHEN status = 'done' THEN 1 ELSE 0 END) AS done_count
                FROM tasks
                WHERE assigned_to = :member_id AND project_id IN ({placeholders})
                GROUP BY project_id
            """),
            params,
        )
        for row in project_tasks_result.fetchall():
            task_counts[row[0]] = {"total": row[1], "done": row[2]}

    # =========================
    # Build response
    # =========================
    projects = []
    for proj_id, proj_data in project_map.items():
        counts = task_counts.get(proj_id, {"total": 0, "done": 0})
        projects.append(
            MemberProjectItem(
                id=proj_data["id"],
                name=proj_data["name"],
                status=proj_data["status"],
                startDate=proj_data["startDate"],
                endDate=proj_data["endDate"],
                role=proj_data["role"],
                taskCount=counts["total"],
                doneTaskCount=counts["done"],
            )
        )

    return MemberProjectsResponse(projects=projects)

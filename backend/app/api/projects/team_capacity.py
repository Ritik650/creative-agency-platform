"""
Project Team Capacity API endpoint.

This module provides the endpoint for getting team capacity information
for a specific project, including per-member utilization and other projects.
"""

from typing import Annotated, Optional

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


class TeamCapacityUserInfo(BaseModel):
    id: str
    name: str
    email: str
    role: str
    jobTitle: Optional[str] = None
    weeklyCapacity: int


class OtherProjectInfo(BaseModel):
    id: str
    name: str


class TeamCapacityMemberInfo(BaseModel):
    user: TeamCapacityUserInfo
    assignedHours: int
    capacity: int
    utilizationPercent: int
    isOverloaded: bool
    otherProjects: list[OtherProjectInfo] = []


class TeamCapacityResponse(BaseModel):
    members: list[TeamCapacityMemberInfo]


# =========================
# Endpoint
# =========================


@router.get(
    "/{project_id}/team-capacity",
    response_model=TeamCapacityResponse,
    summary="Get project team capacity",
    description="Get team capacity information for a project, including per-member utilization and other projects.",
    openapi_extra={"x-user-stories": ["Story 2.1 - Effort Estimation and Capacity Monitoring", "Story 3.3 - Client Data Isolation"]},
)
def get_project_team_capacity(
    project_id: str,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> TeamCapacityResponse:
    role = current_user["role"]
    user_id = current_user["user_id"]

    # =========================
    # Validate Role
    # =========================
    valid_roles = [
        "agency_owner",
        "ops_admin",
        "project_manager",
        "team_member",
        "client",
    ]
    if role not in valid_roles:
        raise HTTPException(
            status_code=403, detail="You don't have access to this project"
        )

    # =========================
    # Check Project Exists
    # =========================
    project_result = db.execute(
        text("""
            SELECT id FROM projects WHERE id = :project_id
        """),
        {"project_id": project_id},
    )
    if not project_result.fetchone():
        raise HTTPException(status_code=404, detail="Project not found")

    # =========================
    # Role-Based Access Check
    # =========================
    if role not in ["agency_owner", "ops_admin"]:
        has_access = False

        if role == "client":
            access_result = db.execute(
                text("""
                    SELECT 1 FROM projects p
                    WHERE p.id = :project_id
                    AND p.client_id IN (SELECT id FROM clients WHERE user_id = :user_id)
                """),
                {"project_id": project_id, "user_id": user_id},
            )
            has_access = access_result.fetchone() is not None

        elif role == "project_manager":
            access_result = db.execute(
                text("""
                    SELECT 1 FROM projects
                    WHERE id = :project_id AND project_manager_id = :user_id
                """),
                {"project_id": project_id, "user_id": user_id},
            )
            has_access = access_result.fetchone() is not None

        elif role == "team_member":
            access_result = db.execute(
                text("""
                    SELECT 1 FROM project_team_members
                    WHERE project_id = :project_id AND user_id = :user_id
                """),
                {"project_id": project_id, "user_id": user_id},
            )
            has_access = access_result.fetchone() is not None

        if not has_access:
            raise HTTPException(
                status_code=403, detail="You don't have access to this project"
            )

    # =========================
    # Get Team Members
    # =========================
    members_result = db.execute(
        text("""
            SELECT u.id, u.name, u.email, u.role, u.job_title, u.weekly_capacity
            FROM users u
            JOIN project_team_members ptm ON u.id = ptm.user_id
            WHERE ptm.project_id = :project_id
            ORDER BY u.name
        """),
        {"project_id": project_id},
    )
    members_rows = members_result.fetchall()

    if not members_rows:
        return TeamCapacityResponse(members=[])

    member_ids = [row[0] for row in members_rows]

    # =========================
    # Get Assigned Hours per Member (for this project)
    # =========================
    hours_result = db.execute(
        text("""
            SELECT assigned_to, COALESCE(SUM(estimated_hours), 0) AS assigned_hours
            FROM tasks
            WHERE project_id = :project_id AND assigned_to = ANY(:member_ids)
            GROUP BY assigned_to
        """),
        {"project_id": project_id, "member_ids": member_ids},
    )
    hours_map = {row[0]: int(row[1]) for row in hours_result.fetchall()}

    # =========================
    # Get Other Projects per Member
    # =========================
    other_projects_result = db.execute(
        text("""
            SELECT ptm.user_id, p.id, p.name
            FROM project_team_members ptm
            JOIN projects p ON ptm.project_id = p.id
            WHERE ptm.user_id = ANY(:member_ids) AND ptm.project_id != :project_id
            ORDER BY ptm.user_id, p.name
        """),
        {"member_ids": member_ids, "project_id": project_id},
    )
    other_projects_map: dict[str, list[OtherProjectInfo]] = {}
    for row in other_projects_result.fetchall():
        uid, pid, pname = row
        if uid not in other_projects_map:
            other_projects_map[uid] = []
        other_projects_map[uid].append(OtherProjectInfo(id=pid, name=pname))

    # =========================
    # Build Response
    # =========================
    members = []
    for row in members_rows:
        uid, name, email, urole, job_title, weekly_capacity = row
        assigned_hours = hours_map.get(uid, 0)
        capacity = weekly_capacity or 0
        utilization = round((assigned_hours / capacity) * 100) if capacity > 0 else 0
        is_overloaded = assigned_hours > capacity

        members.append(
            TeamCapacityMemberInfo(
                user=TeamCapacityUserInfo(
                    id=uid,
                    name=name,
                    email=email,
                    role=urole,
                    jobTitle=job_title,
                    weeklyCapacity=capacity,
                ),
                assignedHours=assigned_hours,
                capacity=capacity,
                utilizationPercent=utilization,
                isOverloaded=is_overloaded,
                otherProjects=other_projects_map.get(uid, []),
            )
        )

    return TeamCapacityResponse(members=members)

"""
Assignable Users API endpoint.

This module provides the endpoint for getting assignable users for a project
with their total capacity across all projects.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.db.dependencies import get_db

router = APIRouter()


class AssignableUser(BaseModel):
    id: str
    name: str
    email: str
    role: str
    jobTitle: str | None
    weeklyCapacity: int
    totalAssignedHours: int
    utilizationPercent: int
    isOverloaded: bool


class AssignableUsersResponse(BaseModel):
    users: list[AssignableUser]


@router.get(
    "/{project_id}/assignable-users",
    response_model=AssignableUsersResponse,
    summary="Get assignable users for a project",
    description="Get users who can be assigned tasks in this project, including their total capacity across all projects.",
    openapi_extra={
        "x-user-stories": ["Story 2.1 - Effort Estimation and Capacity Monitoring"]
    },
)
def get_assignable_users(
    project_id: str,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> AssignableUsersResponse:
    role = current_user["role"]
    user_id = current_user["user_id"]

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

    project_result = db.execute(
        text("""
            SELECT id, project_manager_id FROM projects WHERE id = :project_id
        """),
        {"project_id": project_id},
    )
    project_row = project_result.fetchone()
    if not project_row:
        raise HTTPException(status_code=404, detail="Project not found")

    project_manager_id = project_row[1]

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

    user_ids = set()

    if project_manager_id:
        user_ids.add(project_manager_id)

    team_members_result = db.execute(
        text("""
            SELECT user_id FROM project_team_members
            WHERE project_id = :project_id
        """),
        {"project_id": project_id},
    )
    for row in team_members_result.fetchall():
        user_ids.add(row[0])

    if not user_ids:
        return AssignableUsersResponse(users=[])

    user_ids_list = list(user_ids)

    users_result = db.execute(
        text("""
            SELECT id, name, email, role, job_title, weekly_capacity
            FROM users
            WHERE id = ANY(:user_ids)
            ORDER BY name
        """),
        {"user_ids": user_ids_list},
    )
    users_rows = users_result.fetchall()

    hours_result = db.execute(
        text("""
            SELECT assigned_to, COALESCE(SUM(estimated_hours), 0) AS total_hours
            FROM tasks
            WHERE assigned_to = ANY(:user_ids)
            GROUP BY assigned_to
        """),
        {"user_ids": user_ids_list},
    )
    hours_map = {row[0]: int(row[1]) for row in hours_result.fetchall()}

    users = []
    for row in users_rows:
        uid, name, email, urole, job_title, weekly_capacity = row
        total_assigned_hours = hours_map.get(uid, 0)
        capacity = weekly_capacity or 0
        utilization_percent = (
            round((total_assigned_hours / capacity) * 100) if capacity > 0 else 0
        )
        is_overloaded = total_assigned_hours > capacity

        users.append(
            AssignableUser(
                id=uid,
                name=name,
                email=email,
                role=urole,
                jobTitle=job_title,
                weeklyCapacity=capacity,
                totalAssignedHours=total_assigned_hours,
                utilizationPercent=utilization_percent,
                isOverloaded=is_overloaded,
            )
        )

    return AssignableUsersResponse(users=users)

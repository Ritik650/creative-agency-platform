"""
Team Members API endpoint.

This module provides the endpoint for getting all team members with
their capacity, task counts, and project counts.
Restricted to agency_owner and ops_admin roles.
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


class TeamMemberResponse(BaseModel):
    id: str
    name: str
    email: str
    role: str
    jobTitle: str | None
    weeklyCapacity: int
    assignedHours: int
    utilizationPercent: int
    isOverloaded: bool
    taskCount: int
    projectCount: int


class TeamMembersListResponse(BaseModel):
    members: list[TeamMemberResponse]


# =========================
# Endpoint
# =========================


@router.get(
    "/members",
    response_model=TeamMembersListResponse,
    summary="Get all team members with stats",
    description="Get all users with their capacity, task counts, and project counts. Restricted to agency_owner and ops_admin.",
    openapi_extra={"x-user-stories": "Story 2.1 - Effort Estimation and Capacity Monitoring, Story 3.3 - Client Data Isolation"},
)
def get_team_members(
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> TeamMembersListResponse:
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
    # Fetch all users
    # =========================
    users_result = db.execute(
        text("""
            SELECT id, name, email, role, job_title, weekly_capacity
            FROM users
            ORDER BY
                CASE role
                    WHEN 'agency_owner' THEN 1
                    WHEN 'ops_admin' THEN 2
                    WHEN 'project_manager' THEN 3
                    WHEN 'team_member' THEN 4
                    WHEN 'client' THEN 5
                    ELSE 6
                END,
                name
        """),
    )
    users_rows = users_result.fetchall()

    # =========================
    # Fetch task counts per user
    # =========================
    task_counts_result = db.execute(
        text("""
            SELECT assigned_to, COUNT(*) AS task_count, COALESCE(SUM(estimated_hours), 0) AS assigned_hours
            FROM tasks
            GROUP BY assigned_to
        """),
    )
    task_counts = {}
    task_hours = {}
    for row in task_counts_result.fetchall():
        task_counts[row[0]] = row[1]
        task_hours[row[0]] = int(row[2])

    # =========================
    # Fetch project counts per user
    # =========================
    # Projects where user is a team member
    member_projects_result = db.execute(
        text("""
            SELECT user_id, COUNT(*) AS project_count
            FROM project_team_members
            GROUP BY user_id
        """),
    )
    member_projects = {}
    for row in member_projects_result.fetchall():
        member_projects[row[0]] = row[1]

    # Projects where user is the project manager
    pm_projects_result = db.execute(
        text("""
            SELECT project_manager_id, COUNT(*) AS project_count
            FROM projects
            GROUP BY project_manager_id
        """),
    )
    pm_projects = {}
    for row in pm_projects_result.fetchall():
        pm_projects[row[0]] = row[1]

    # =========================
    # Build response
    # =========================
    members = []
    for user_row in users_rows:
        user_id, name, email, user_role, job_title, weekly_capacity = user_row

        assigned_hours = task_hours.get(user_id, 0)
        utilization_percent = (
            round((assigned_hours / weekly_capacity) * 100)
            if weekly_capacity > 0
            else 0
        )
        project_count = member_projects.get(user_id, 0) + pm_projects.get(user_id, 0)

        members.append(
            TeamMemberResponse(
                id=user_id,
                name=name,
                email=email,
                role=user_role,
                jobTitle=job_title,
                weeklyCapacity=weekly_capacity,
                assignedHours=assigned_hours,
                utilizationPercent=utilization_percent,
                isOverloaded=utilization_percent > 100,
                taskCount=task_counts.get(user_id, 0),
                projectCount=project_count,
            )
        )

    return TeamMembersListResponse(members=members)

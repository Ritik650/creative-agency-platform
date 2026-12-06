"""
Team Member Detail API endpoint.

This module provides the endpoint for getting a single team member's
overview, including capacity, task summary, and assigned projects.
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


class TaskSummary(BaseModel):
    total: int
    todo: int
    inProgress: int
    inReview: int
    done: int
    blocked: int
    estimatedHours: int
    loggedHours: int


class Capacity(BaseModel):
    assignedHours: int
    capacity: int
    utilizationPercent: int
    isOverloaded: bool


class MemberProject(BaseModel):
    id: str
    name: str
    status: str
    startDate: str | None
    endDate: str | None
    role: str  # "pm" or "member"
    taskCount: int
    doneTaskCount: int


class TeamMemberDetailResponse(BaseModel):
    id: str
    name: str
    email: str
    role: str
    jobTitle: str | None
    weeklyCapacity: int
    taskSummary: TaskSummary
    capacity: Capacity
    projects: list[MemberProject]


# =========================
# Endpoint
# =========================


@router.get(
    "/members/{member_id}",
    response_model=TeamMemberDetailResponse,
    summary="Get team member detail with stats",
    description="Get a single team member's overview including capacity, task summary, and assigned projects. Restricted to agency_owner and ops_admin.",
    openapi_extra={"x-user-stories": ["Story 2.1 - Effort Estimation and Capacity Monitoring", "Story 3.3 - Client Data Isolation"]},
)
def get_team_member_detail(
    member_id: str,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> TeamMemberDetailResponse:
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
    # Fetch user
    # =========================
    user_result = db.execute(
        text("""
            SELECT id, name, email, role, job_title, weekly_capacity
            FROM users
            WHERE id = :member_id
        """),
        {"member_id": member_id},
    )
    user_row = user_result.fetchone()

    if not user_row:
        raise HTTPException(status_code=404, detail="Member not found")

    user_id, name, email, user_role, job_title, weekly_capacity = user_row

    # =========================
    # Task Summary
    # =========================
    task_result = db.execute(
        text("""
            SELECT
                COUNT(*) AS total,
                COALESCE(SUM(CASE WHEN status = 'todo' THEN 1 ELSE 0 END), 0) AS todo,
                COALESCE(SUM(CASE WHEN status = 'in_progress' THEN 1 ELSE 0 END), 0) AS in_progress,
                COALESCE(SUM(CASE WHEN status = 'in_review' THEN 1 ELSE 0 END), 0) AS in_review,
                COALESCE(SUM(CASE WHEN status = 'done' THEN 1 ELSE 0 END), 0) AS done,
                COALESCE(SUM(CASE WHEN status = 'blocked' THEN 1 ELSE 0 END), 0) AS blocked,
                COALESCE(SUM(estimated_hours), 0) AS estimated_hours,
                COALESCE(SUM(logged_hours), 0) AS logged_hours
            FROM tasks
            WHERE assigned_to = :member_id
        """),
        {"member_id": member_id},
    )
    task_row = task_result.fetchone()

    task_summary = TaskSummary(
        total=task_row[0],
        todo=task_row[1],
        inProgress=task_row[2],
        inReview=task_row[3],
        done=task_row[4],
        blocked=task_row[5],
        estimatedHours=task_row[6],
        loggedHours=task_row[7],
    )

    # =========================
    # Capacity
    # =========================
    assigned_hours = int(task_summary.estimatedHours)
    utilization_percent = (
        round((assigned_hours / weekly_capacity) * 100) if weekly_capacity > 0 else 0
    )

    capacity = Capacity(
        assignedHours=assigned_hours,
        capacity=weekly_capacity,
        utilizationPercent=utilization_percent,
        isOverloaded=utilization_percent > 100,
    )

    # =========================
    # Projects (as team member)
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
    # Projects (as project manager)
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
    # Task counts per project
    # =========================
    if project_map:
        project_ids = list(project_map.keys())
        # Use IN clause with positional params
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
        task_counts = {}
        for row in project_tasks_result.fetchall():
            task_counts[row[0]] = {"total": row[1], "done": row[2]}
    else:
        task_counts = {}

    # Build project list
    projects = []
    for proj_id, proj_data in project_map.items():
        counts = task_counts.get(proj_id, {"total": 0, "done": 0})
        projects.append(
            MemberProject(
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

    return TeamMemberDetailResponse(
        id=user_id,
        name=name,
        email=email,
        role=user_role,
        jobTitle=job_title,
        weeklyCapacity=weekly_capacity,
        taskSummary=task_summary,
        capacity=capacity,
        projects=projects,
    )

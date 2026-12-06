"""
Project Detail API endpoint.

This module provides the endpoint for getting a project overview summary
by project ID, including aggregated stats for tasks, milestones, budget,
timesheets, and team capacity.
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


class ClientInfo(BaseModel):
    id: str
    name: str
    industry: str


class ManagerInfo(BaseModel):
    id: str
    name: str
    email: str
    jobTitle: Optional[str] = None


class TeamMemberInfo(BaseModel):
    id: str
    name: str
    role: str
    jobTitle: Optional[str] = None


class TaskStats(BaseModel):
    total: int
    todo: int
    inProgress: int
    inReview: int
    done: int
    blocked: int


class MilestoneStats(BaseModel):
    total: int
    completed: int
    inProgress: int
    pending: int


class BudgetStats(BaseModel):
    total: float
    approved: float
    pending: float
    spent: float


class TimeStats(BaseModel):
    estimated: int
    logged: int
    billable: int
    nonBillable: int


class TeamStats(BaseModel):
    size: int
    capacity: int
    allocated: int


class ProjectDetailResponse(BaseModel):
    projectId: str
    name: str
    description: Optional[str] = None
    status: str
    priority: str
    startDate: Optional[str] = None
    endDate: Optional[str] = None
    totalBudget: Optional[float] = None
    currency: Optional[str] = None
    tags: list[str] = []
    createdAt: str
    updatedAt: str
    client: Optional[ClientInfo] = None
    projectManager: Optional[ManagerInfo] = None
    teamMembers: list[TeamMemberInfo] = []
    progress: int
    tasks: TaskStats
    milestones: MilestoneStats
    budget: BudgetStats
    time: TimeStats
    team: TeamStats


# =========================
# Endpoint
# =========================


@router.get(
    "/{project_id}/overviewstats",
    response_model=ProjectDetailResponse,
    summary="Get project overview summary",
    description="Get aggregated overview stats for a project by ID, including task counts, milestone progress, budget summary, time tracking, and team capacity.",
    openapi_extra={
        "x-user-stories": "Story 1.2 - Project Retrieval and Filtering, Story 2.1 - Effort Estimation and Capacity Monitoring, Story 3.2 - Real-Time Budget Utilization Monitoring, Story 3.3 - Client Data Isolation"
    },
)
def get_project_detail(
    project_id: str,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ProjectDetailResponse:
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
    # Check Project Exists & Fetch Project Data
    # =========================
    project_result = db.execute(
        text("""
            SELECT id, name, description, client_id, project_manager_id,
                   status, priority, start_date, end_date, total_budget,
                   currency, tags, created_at, updated_at
            FROM projects
            WHERE id = :project_id
        """),
        {"project_id": project_id},
    )
    project_row = project_result.fetchone()

    if not project_row:
        raise HTTPException(status_code=404, detail="Project not found")

    (
        proj_id,
        proj_name,
        proj_description,
        client_id,
        pm_id,
        proj_status,
        proj_priority,
        proj_start_date,
        proj_end_date,
        proj_total_budget,
        proj_currency,
        proj_tags,
        proj_created_at,
        proj_updated_at,
    ) = project_row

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
    # Task Stats
    # =========================
    task_result = db.execute(
        text("""
            SELECT
                COUNT(*) AS total,
                COALESCE(SUM(CASE WHEN status = 'todo' THEN 1 ELSE 0 END), 0) AS todo,
                COALESCE(SUM(CASE WHEN status = 'in_progress' THEN 1 ELSE 0 END), 0) AS in_progress,
                COALESCE(SUM(CASE WHEN status = 'in_review' THEN 1 ELSE 0 END), 0) AS in_review,
                COALESCE(SUM(CASE WHEN status = 'done' THEN 1 ELSE 0 END), 0) AS done,
                COALESCE(SUM(CASE WHEN status = 'blocked' THEN 1 ELSE 0 END), 0) AS blocked
            FROM tasks
            WHERE project_id = :project_id
        """),
        {"project_id": project_id},
    )
    task_row = task_result.fetchone()

    tasks = TaskStats(
        total=task_row[0],
        todo=task_row[1],
        inProgress=task_row[2],
        inReview=task_row[3],
        done=task_row[4],
        blocked=task_row[5],
    )

    # =========================
    # Milestone Stats
    # =========================
    milestone_result = db.execute(
        text("""
            SELECT
                COUNT(*) AS total,
                COALESCE(SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END), 0) AS completed,
                COALESCE(SUM(CASE WHEN status = 'in_progress' THEN 1 ELSE 0 END), 0) AS in_progress,
                COALESCE(SUM(CASE WHEN status = 'pending' THEN 1 ELSE 0 END), 0) AS pending
            FROM milestones
            WHERE project_id = :project_id
        """),
        {"project_id": project_id},
    )
    milestone_row = milestone_result.fetchone()

    milestones = MilestoneStats(
        total=milestone_row[0],
        completed=milestone_row[1],
        inProgress=milestone_row[2],
        pending=milestone_row[3],
    )

    # =========================
    # Budget Stats
    # =========================
    budget_result = db.execute(
        text("""
            SELECT
                COALESCE(SUM(CASE WHEN status = 'approved' THEN total_amount ELSE 0 END), 0) AS approved,
                COALESCE(SUM(CASE WHEN status = 'pending' THEN total_amount ELSE 0 END), 0) AS pending
            FROM budget_requests
            WHERE project_id = :project_id
        """),
        {"project_id": project_id},
    )
    budget_row = budget_result.fetchone()

    expense_result = db.execute(
        text("""
            SELECT COALESCE(SUM(amount), 0) AS spent
            FROM expenses
            WHERE project_id = :project_id
        """),
        {"project_id": project_id},
    )
    expense_row = expense_result.fetchone()

    budget = BudgetStats(
        total=float(proj_total_budget),
        approved=float(budget_row[0]),
        pending=float(budget_row[1]),
        spent=float(expense_row[0]),
    )

    # =========================
    # Time Stats
    # =========================
    time_result = db.execute(
        text("""
            SELECT
                COALESCE(SUM(estimated_hours), 0) AS estimated,
                COALESCE(SUM(logged_hours), 0) AS logged
            FROM tasks
            WHERE project_id = :project_id
        """),
        {"project_id": project_id},
    )
    time_row = time_result.fetchone()

    timesheet_result = db.execute(
        text("""
            SELECT
                COALESCE(SUM(CASE WHEN billable = true THEN hours ELSE 0 END), 0) AS billable,
                COALESCE(SUM(CASE WHEN billable = false THEN hours ELSE 0 END), 0) AS non_billable
            FROM timesheet_entries
            WHERE project_id = :project_id
        """),
        {"project_id": project_id},
    )
    timesheet_row = timesheet_result.fetchone()

    time_stats = TimeStats(
        estimated=int(time_row[0]),
        logged=int(time_row[1]),
        billable=int(timesheet_row[0]),
        nonBillable=int(timesheet_row[1]),
    )

    # =========================
    # Team Stats
    # =========================
    team_result = db.execute(
        text("""
            SELECT COUNT(*) AS size
            FROM project_team_members
            WHERE project_id = :project_id
        """),
        {"project_id": project_id},
    )
    team_row = team_result.fetchone()
    team_size = team_row[0]

    capacity_result = db.execute(
        text("""
            SELECT COALESCE(SUM(u.weekly_capacity), 0) AS capacity
            FROM project_team_members ptm
            JOIN users u ON ptm.user_id = u.id
            WHERE ptm.project_id = :project_id
        """),
        {"project_id": project_id},
    )
    capacity_row = capacity_result.fetchone()
    total_capacity = capacity_row[0]

    # Calculate allocated hours from tasks assigned to team members on this project
    allocated_result = db.execute(
        text("""
            SELECT COALESCE(SUM(t.estimated_hours), 0) AS allocated
            FROM tasks t
            WHERE t.project_id = :project_id
        """),
        {"project_id": project_id},
    )
    allocated_row = allocated_result.fetchone()

    team = TeamStats(
        size=team_size,
        capacity=int(total_capacity),
        allocated=int(allocated_row[0]),
    )

    # =========================
    # Client Info
    # =========================
    client_info = None
    if client_id:
        client_result = db.execute(
            text("""
                SELECT id, name, industry
                FROM clients
                WHERE id = :client_id
            """),
            {"client_id": client_id},
        )
        client_row = client_result.fetchone()
        if client_row:
            client_info = ClientInfo(
                id=client_row[0],
                name=client_row[1],
                industry=client_row[2],
            )

    # =========================
    # Project Manager Info
    # =========================
    manager_info = None
    if pm_id:
        pm_result = db.execute(
            text("""
                SELECT id, name, email, job_title
                FROM users
                WHERE id = :pm_id
            """),
            {"pm_id": pm_id},
        )
        pm_row = pm_result.fetchone()
        if pm_row:
            manager_info = ManagerInfo(
                id=pm_row[0],
                name=pm_row[1],
                email=pm_row[2],
                jobTitle=pm_row[3],
            )

    # =========================
    # Team Members
    # =========================
    team_members_result = db.execute(
        text("""
            SELECT u.id, u.name, u.role, u.job_title
            FROM users u
            JOIN project_team_members ptm ON u.id = ptm.user_id
            WHERE ptm.project_id = :project_id
        """),
        {"project_id": project_id},
    )
    team_members = [
        TeamMemberInfo(
            id=row[0],
            name=row[1],
            role=row[2],
            jobTitle=row[3],
        )
        for row in team_members_result.fetchall()
    ]

    # =========================
    # Progress Calculation
    # =========================
    progress = 0
    if tasks.total > 0:
        progress = round((tasks.done / tasks.total) * 100)

    return ProjectDetailResponse(
        projectId=project_id,
        name=proj_name,
        description=proj_description,
        status=proj_status,
        priority=proj_priority,
        startDate=proj_start_date.isoformat() if proj_start_date else None,
        endDate=proj_end_date.isoformat() if proj_end_date else None,
        totalBudget=float(proj_total_budget) if proj_total_budget else None,
        currency=proj_currency,
        tags=proj_tags or [],
        createdAt=proj_created_at.isoformat() if proj_created_at else "",
        updatedAt=proj_updated_at.isoformat() if proj_updated_at else "",
        client=client_info,
        projectManager=manager_info,
        teamMembers=team_members,
        progress=progress,
        tasks=tasks,
        milestones=milestones,
        budget=budget,
        time=time_stats,
        team=team,
    )

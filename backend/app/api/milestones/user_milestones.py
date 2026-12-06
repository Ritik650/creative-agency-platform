"""
User Milestones API endpoint.

GET /api/milestones - Get all milestones accessible to the current user.
"""

from enum import Enum
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.db.dependencies import get_db

router = APIRouter()


class MilestoneStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    OVERDUE = "overdue"


class MilestoneItem(BaseModel):
    id: str
    projectId: str
    projectName: str
    title: str
    description: str
    dueDate: str
    status: str
    order: int
    totalTasks: int
    completedTasks: int


class MilestoneStats(BaseModel):
    total: int
    pending: int
    inProgress: int
    completed: int
    overdue: int


class UserMilestonesResponse(BaseModel):
    milestones: list[MilestoneItem]
    total: int
    page: int
    limit: int
    totalPages: int
    stats: MilestoneStats


@router.get(
    "/",
    response_model=UserMilestonesResponse,
    summary="Get milestones for current user",
    description="Get all milestones accessible to the authenticated user with role-based filtering.",
    openapi_extra={
        "x-user-stories": "Story 1.3 - Automated Milestone Status Tracking, Story 3.3 - Client Data Isolation"
    },
)
def get_user_milestones(
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    status: Annotated[
        Optional[MilestoneStatus], Query(description="Filter by status")
    ] = None,
    project_id: Annotated[
        Optional[str], Query(description="Filter by project ID")
    ] = None,
    page: Annotated[int, Query(ge=1, description="Page number")] = 1,
    limit: Annotated[int, Query(ge=1, le=100, description="Items per page")] = 20,
) -> UserMilestonesResponse:
    role = current_user["role"]
    user_id = current_user["user_id"]

    valid_roles = [
        "agency_owner",
        "ops_admin",
        "client",
        "project_manager",
        "team_member",
    ]
    if role not in valid_roles:
        raise HTTPException(status_code=403, detail="Insufficient permissions")

    base_query = """
        SELECT 
            m.id,
            m.project_id,
            p.name AS project_name,
            m.title,
            m.description,
            m.due_date,
            m.status,
            m."order",
            COALESCE(tc.total_tasks, 0) AS total_tasks,
            COALESCE(tc.completed_tasks, 0) AS completed_tasks
        FROM milestones m
        JOIN projects p ON m.project_id = p.id
        LEFT JOIN LATERAL (
            SELECT
                COUNT(*) AS total_tasks,
                COALESCE(SUM(CASE WHEN t.status = 'done' THEN 1 ELSE 0 END), 0) AS completed_tasks
            FROM tasks t
            WHERE t.milestone_id = m.id
        ) tc ON true
        WHERE 1=1
    """

    count_query = """
        SELECT COUNT(*)
        FROM milestones m
        JOIN projects p ON m.project_id = p.id
        WHERE 1=1
    """

    stats_query = """
        SELECT
            COUNT(*) AS total,
            COALESCE(SUM(CASE WHEN m.status = 'pending' THEN 1 ELSE 0 END), 0),
            COALESCE(SUM(CASE WHEN m.status = 'in_progress' THEN 1 ELSE 0 END), 0),
            COALESCE(SUM(CASE WHEN m.status = 'completed' THEN 1 ELSE 0 END), 0),
            COALESCE(SUM(CASE WHEN m.status = 'overdue' THEN 1 ELSE 0 END), 0)
        FROM milestones m
        JOIN projects p ON m.project_id = p.id
        WHERE 1=1
    """

    params: dict = {}

    if role in ["agency_owner", "ops_admin"]:
        role_filter = ""
    elif role == "project_manager":
        role_filter = " AND p.project_manager_id = :user_id"
        params["user_id"] = user_id
    elif role == "team_member":
        role_filter = " AND p.id IN (SELECT project_id FROM project_team_members WHERE user_id = :user_id)"
        params["user_id"] = user_id
    elif role == "client":
        role_filter = (
            " AND p.client_id IN (SELECT id FROM clients WHERE user_id = :user_id)"
        )
        params["user_id"] = user_id
    else:
        role_filter = " AND 1=0"

    filter_conditions = ""

    if status:
        filter_conditions += " AND m.status = :status"
        params["status"] = status.value

    if project_id:
        filter_conditions += " AND m.project_id = :project_id"
        params["project_id"] = project_id

    total_result = db.execute(
        text(count_query + role_filter + filter_conditions), params
    )
    total = total_result.scalar() or 0

    stats_result = db.execute(text(stats_query + role_filter), params)
    stats_row = stats_result.fetchone()
    stats = MilestoneStats(
        total=stats_row[0] if stats_row else 0,
        pending=stats_row[1] if stats_row else 0,
        inProgress=stats_row[2] if stats_row else 0,
        completed=stats_row[3] if stats_row else 0,
        overdue=stats_row[4] if stats_row else 0,
    )

    total_pages = (total + limit - 1) // limit if total > 0 else 1
    offset = (page - 1) * limit

    order_clause = ' ORDER BY m.due_date ASC, m."order" ASC'
    pagination_clause = " LIMIT :limit OFFSET :offset"
    params["limit"] = limit
    params["offset"] = offset

    full_query = (
        base_query + role_filter + filter_conditions + order_clause + pagination_clause
    )
    result = db.execute(text(full_query), params)
    rows = result.fetchall()

    milestones = [
        MilestoneItem(
            id=r[0],
            projectId=r[1],
            projectName=r[2],
            title=r[3],
            description=r[4],
            dueDate=r[5].isoformat(),
            status=r[6],
            order=r[7],
            totalTasks=r[8],
            completedTasks=r[9],
        )
        for r in rows
    ]

    return UserMilestonesResponse(
        milestones=milestones,
        total=total,
        page=page,
        limit=limit,
        totalPages=total_pages,
        stats=stats,
    )

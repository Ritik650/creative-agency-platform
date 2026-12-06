"""
List Tasks API endpoint.

Retrieve a list of tasks based on the user's role and access level.
Supports filtering by project, milestone, status, assignee, and more.
"""

from typing import Annotated, Optional
from enum import Enum

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.db.dependencies import get_db

router = APIRouter()


# =========================
# Enums
# =========================

class TaskStatus(str, Enum):
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    IN_REVIEW = "in_review"
    DONE = "done"
    BLOCKED = "blocked"


class TaskPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


# =========================
# Schemas
# =========================

class TaskResponse(BaseModel):
    """Response model for a single task."""
    id: str
    projectId: str
    projectName: str
    milestoneId: str
    milestoneTitle: str
    title: str
    description: str | None
    assignedTo: str
    assignedToName: str
    status: str
    priority: str
    estimatedHours: int | None
    loggedHours: int | None
    dueDate: str | None
    completedAt: str | None
    tags: list[str]
    isOverdue: bool


class TasksListResponse(BaseModel):
    """Response model for tasks list with pagination."""
    tasks: list[TaskResponse]
    total: int
    page: int
    limit: int


# =========================
# Endpoint
# =========================

@router.get(
    "/",
    response_model=TasksListResponse,
    summary="List all tasks",
    description="Retrieve a list of tasks based on the user's role and access level.",
    openapi_extra={"x-user-stories": "Story 1.2 - Project Retrieval and Filtering, Story 2.1 - Effort Estimation and Capacity Monitoring, Story 3.3 - Client Data Isolation"},
)
def list_tasks(
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    projectId: Annotated[Optional[str], Query(description="Filter by project ID")] = None,
    milestoneId: Annotated[Optional[str], Query(description="Filter by milestone ID")] = None,
    assignedTo: Annotated[Optional[str], Query(description="Filter by assignee user ID")] = None,
    status: Annotated[Optional[TaskStatus], Query(description="Filter by status")] = None,
    priority: Annotated[Optional[TaskPriority], Query(description="Filter by priority")] = None,
    search: Annotated[Optional[str], Query(description="Search by task title")] = None,
    overdue: Annotated[bool, Query(description="Only return overdue tasks")] = False,
    page: Annotated[int, Query(ge=1, description="Page number")] = 1,
    limit: Annotated[int, Query(ge=1, le=100, description="Items per page (max 100)")] = 50,
) -> TasksListResponse:
    """
    Get tasks accessible to the authenticated user.

    Role-based access control:
    - agency_owner, ops_admin: All tasks
    - project_manager: Tasks from their managed projects
    - team_member: Tasks assigned to them
    - client: Tasks from their client's projects

    Returns:
        TasksListResponse: List of tasks with pagination info.
    """
    role = current_user["role"]
    user_id = current_user["user_id"]

    valid_roles = ["agency_owner", "ops_admin", "client", "project_manager", "team_member"]
    if role not in valid_roles:
        raise HTTPException(status_code=403, detail="Insufficient permissions")

    # =========================
    # Build Base Query
    # =========================
    base_query = """
        SELECT t.id, t.project_id, p.name AS project_name,
               t.milestone_id, COALESCE(m.title, '') AS milestone_title,
               t.title, t.description,
               t.assigned_to, COALESCE(u.name, 'Unassigned') AS assigned_to_name,
               t.status, t.priority,
               t.estimated_hours, t.logged_hours,
               t.due_date, t.completed_at, t.tags,
               CASE WHEN t.due_date < CURRENT_DATE AND t.status NOT IN ('done') THEN true ELSE false END AS is_overdue
        FROM tasks t
        JOIN projects p ON t.project_id = p.id
        LEFT JOIN milestones m ON t.milestone_id = m.id
        LEFT JOIN users u ON t.assigned_to = u.id
        WHERE 1=1
    """

    count_query = """
        SELECT COUNT(*)
        FROM tasks t
        JOIN projects p ON t.project_id = p.id
        LEFT JOIN milestones m ON t.milestone_id = m.id
        LEFT JOIN users u ON t.assigned_to = u.id
        WHERE 1=1
    """

    params: dict = {}

    # =========================
    # Role-Based Filtering
    # =========================
    if role in ["agency_owner", "ops_admin"]:
        role_filter = ""
    elif role == "project_manager":
        role_filter = " AND t.project_id IN (SELECT id FROM projects WHERE project_manager_id = :user_id)"
        params["user_id"] = user_id
    elif role == "team_member":
        role_filter = " AND t.assigned_to = :user_id"
        params["user_id"] = user_id
    elif role == "client":
        role_filter = (
            " AND t.project_id IN ("
            "SELECT id FROM projects WHERE client_id IN ("
            "SELECT id FROM clients WHERE user_id = :user_id))"
        )
        params["user_id"] = user_id
    else:
        role_filter = " AND 1=0"

    # =========================
    # Query Parameter Filters
    # =========================
    filter_conditions = ""

    if projectId:
        filter_conditions += " AND t.project_id = :project_id"
        params["project_id"] = projectId

    if milestoneId:
        filter_conditions += " AND t.milestone_id = :milestone_id"
        params["milestone_id"] = milestoneId

    if assignedTo:
        filter_conditions += " AND t.assigned_to = :assigned_to"
        params["assigned_to"] = assignedTo

    if status:
        filter_conditions += " AND t.status = :status"
        params["status"] = status.value

    if priority:
        filter_conditions += " AND t.priority = :priority"
        params["priority"] = priority.value

    if search:
        filter_conditions += " AND t.title ILIKE '%' || :search || '%'"
        params["search"] = search

    if overdue:
        filter_conditions += " AND (t.due_date < CURRENT_DATE AND t.status NOT IN ('done'))"

    # =========================
    # Execute Count Query
    # =========================
    full_count_query = count_query + role_filter + filter_conditions
    total = db.execute(text(full_count_query), params).scalar() or 0

    # =========================
    # Execute Data Query
    # =========================
    offset = (page - 1) * limit
    params["limit"] = limit
    params["offset"] = offset

    order_clause = " ORDER BY t.due_date, t.priority DESC"
    pagination_clause = " LIMIT :limit OFFSET :offset"
    full_data_query = base_query + role_filter + filter_conditions + order_clause + pagination_clause

    rows = db.execute(text(full_data_query), params).fetchall()

    # =========================
    # Build Response
    # =========================
    tasks = []
    for row in rows:
        (
            task_id, project_id, project_name,
            milestone_id, milestone_title,
            title, description,
            assigned_to, assigned_to_name,
            task_status, task_priority,
            estimated_hours, logged_hours,
            due_date, completed_at, tags,
            is_overdue,
        ) = row

        tasks.append(TaskResponse(
            id=task_id,
            projectId=project_id,
            projectName=project_name,
            milestoneId=milestone_id,
            milestoneTitle=milestone_title,
            title=title,
            description=description,
            assignedTo=assigned_to,
            assignedToName=assigned_to_name,
            status=task_status,
            priority=task_priority,
            estimatedHours=estimated_hours,
            loggedHours=logged_hours,
            dueDate=due_date.isoformat() if due_date else None,
            completedAt=completed_at.isoformat() if completed_at else None,
            tags=tags or [],
            isOverdue=bool(is_overdue),
        ))

    return TasksListResponse(
        tasks=tasks,
        total=total,
        page=page,
        limit=limit,
    )

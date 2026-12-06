"""
Projects by User API endpoint.

This module provides the endpoint for getting projects accessible to the
authenticated user with role-based access control.
"""

from typing import Annotated, Optional
from datetime import date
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

class ProjectStatus(str, Enum):
    PLANNING = "planning"
    IN_PROGRESS = "in_progress"
    REVIEW = "review"
    ON_HOLD = "on_hold"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class ProjectPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


# =========================
# Schemas
# =========================

class ProjectResponse(BaseModel):
    """Response model for a single project."""
    id: str
    name: str
    description: str | None
    clientId: str | None
    clientName: str | None
    projectManagerId: str | None
    projectManagerName: str | None
    status: str
    priority: str
    startDate: str | None
    endDate: str | None
    totalBudget: float | None
    currency: str | None
    tags: list[str]
    createdAt: str
    updatedAt: str


class ProjectsListResponse(BaseModel):
    """Response model for projects list with pagination."""
    projects: list[ProjectResponse]
    total: int
    page: int
    limit: int
    totalPages: int


# =========================
# Endpoint
# =========================

@router.get(
    "/user",
    response_model=ProjectsListResponse,
    summary="Get projects accessible to the current user",
    description="Get projects accessible to the authenticated user with role-based filtering.",
    openapi_extra={"x-user-stories": "Story 1.2 - Project Retrieval and Filtering, Story 3.3 - Client Data Isolation"},
)
def get_user_projects(
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    search: Annotated[Optional[str], Query(description="Search in project name or client name")] = None,
    client_id: Annotated[Optional[str], Query(description="Filter by client ID")] = None,
    status: Annotated[Optional[ProjectStatus], Query(description="Filter by status")] = None,
    priority: Annotated[Optional[ProjectPriority], Query(description="Filter by priority")] = None,
    start_date_from: Annotated[Optional[date], Query(description="Filter projects starting from date (ISO format)")] = None,
    start_date_to: Annotated[Optional[date], Query(description="Filter projects starting until date (ISO format)")] = None,
    page: Annotated[int, Query(ge=1, description="Page number")] = 1,
    limit: Annotated[int, Query(ge=1, le=100, description="Items per page (max 100)")] = 20,
) -> ProjectsListResponse:
    """
    Get projects accessible to the authenticated user.

    Role-based access control:
    - agency_owner, ops_admin: Return all projects
    - client: Return only projects where client.user_id matches current user
    - project_manager: Return projects they manage
    - team_member: Return projects they are assigned to via project_team_members

    Query parameters:
    - search: Search term for project name or client name
    - client_id: Filter by client ID
    - status: Filter by status
    - priority: Filter by priority
    - start_date_from: Filter projects with start_date >= this date
    - start_date_to: Filter projects with start_date <= this date
    - page: Page number for pagination
    - limit: Items per page

    Returns:
        ProjectsListResponse: List of projects with pagination info.
    """
    role = current_user["role"]
    user_id = current_user["user_id"]

    # =========================
    # Validate Role
    # =========================
    valid_roles = ["agency_owner", "ops_admin", "client", "project_manager", "team_member"]
    if role not in valid_roles:
        raise HTTPException(
            status_code=403,
            detail="Insufficient permissions"
        )

    # =========================
    # Build Base Query
    # =========================
    base_query = """
        SELECT 
            p.id,
            p.name,
            p.description,
            p.client_id,
            c.name AS client_name,
            p.project_manager_id,
            u.name AS project_manager_name,
            p.status,
            p.priority,
            p.start_date,
            p.end_date,
            p.total_budget,
            p.currency,
            p.tags,
            p.created_at,
            p.updated_at
        FROM projects p
        LEFT JOIN clients c ON p.client_id = c.id
        LEFT JOIN users u ON p.project_manager_id = u.id
        WHERE 1=1
    """

    count_query = """
        SELECT COUNT(*)
        FROM projects p
        LEFT JOIN clients c ON p.client_id = c.id
        WHERE 1=1
    """

    params: dict = {}

    # =========================
    # Role-Based Filtering
    # =========================
    if role in ["agency_owner", "ops_admin"]:
        # No additional filtering - sees all projects
        role_filter = ""
    elif role == "client":
        # Filter by client.user_id = current user
        role_filter = " AND p.client_id IN (SELECT id FROM clients WHERE user_id = :user_id)"
        params["user_id"] = user_id
    elif role == "project_manager":
        # Filter by project_manager_id = current user
        role_filter = " AND p.project_manager_id = :user_id"
        params["user_id"] = user_id
    elif role == "team_member":
        # Filter via project_team_members junction table
        role_filter = " AND p.id IN (SELECT project_id FROM project_team_members WHERE user_id = :user_id)"
        params["user_id"] = user_id
    else:
        # Should not reach here due to earlier validation
        role_filter = " AND 1=0"

    # =========================
    # Query Parameter Filters
    # =========================
    filter_conditions = ""

    if search:
        filter_conditions += """
            AND (
                p.name ILIKE '%' || :search || '%'
                OR c.name ILIKE '%' || :search || '%'
            )
        """
        params["search"] = search

    if client_id:
        filter_conditions += " AND p.client_id = :client_id"
        params["client_id"] = client_id

    if status:
        filter_conditions += " AND p.status = :status"
        params["status"] = status.value

    if priority:
        filter_conditions += " AND p.priority = :priority"
        params["priority"] = priority.value

    if start_date_from:
        filter_conditions += " AND p.start_date >= :start_date_from"
        params["start_date_from"] = start_date_from

    if start_date_to:
        filter_conditions += " AND p.start_date <= :start_date_to"
        params["start_date_to"] = start_date_to

    # =========================
    # Execute Count Query
    # =========================
    full_count_query = count_query + role_filter + filter_conditions
    total_result = db.execute(text(full_count_query), params)
    total = total_result.scalar() or 0

    # Calculate pagination
    total_pages = (total + limit - 1) // limit if total > 0 else 1
    offset = (page - 1) * limit

    # =========================
    # Execute Data Query
    # =========================
    order_clause = " ORDER BY p.created_at DESC"
    pagination_clause = " LIMIT :limit OFFSET :offset"
    params["limit"] = limit
    params["offset"] = offset

    full_data_query = base_query + role_filter + filter_conditions + order_clause + pagination_clause
    result = db.execute(text(full_data_query), params)
    rows = result.fetchall()

    # =========================
    # Build Response
    # =========================
    projects = []
    for row in rows:
        (
            proj_id, name, description, client_id_val, client_name,
            project_manager_id, project_manager_name, proj_status, proj_priority,
            start_date, end_date, total_budget, currency, tags,
            created_at, updated_at
        ) = row

        projects.append(
            ProjectResponse(
                id=proj_id,
                name=name,
                description=description,
                clientId=client_id_val,
                clientName=client_name,
                projectManagerId=project_manager_id,
                projectManagerName=project_manager_name,
                status=proj_status,
                priority=proj_priority,
                startDate=start_date.isoformat() if start_date else None,
                endDate=end_date.isoformat() if end_date else None,
                totalBudget=float(total_budget) if total_budget else None,
                currency=currency,
                tags=tags or [],
                createdAt=created_at.isoformat() if created_at else "",
                updatedAt=updated_at.isoformat() if updated_at else "",
            )
        )

    return ProjectsListResponse(
        projects=projects,
        total=total,
        page=page,
        limit=limit,
        totalPages=total_pages,
    )

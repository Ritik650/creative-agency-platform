"""
User details API endpoints.
"""

from typing import Annotated, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import text
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.auth.dependencies import get_current_user
from app.db.dependencies import get_db

router = APIRouter(tags=["users"])


class UserResponse(BaseModel):
    """User data response model."""

    id: str
    email: str
    name: str
    role: str
    job_title: Optional[str] = None
    weekly_capacity: Optional[int] = None
    avatar: Optional[str] = None


class UserListItem(BaseModel):
    """User item in list response."""

    id: str
    email: str
    name: str
    role: str
    job_title: Optional[str] = None
    weekly_capacity: Optional[int] = None


class UserListResponse(BaseModel):
    """Paginated list of users."""

    items: List[UserListItem]
    total: int
    page: int
    page_size: int


@router.get(
    "/userdetails",
    response_model=UserResponse,
    summary="Get user data",
    description="Get any user's data using their user ID, name, or email. Requires specific roles.",
    openapi_extra={"x-user-stories": "Story 2.1 - Effort Estimation and Capacity Monitoring, Story 3.3 - Client Data Isolation"},
)
def get_user_data(
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    id: Optional[str] = Query(None, description="User ID"),
    name: Optional[str] = Query(None, description="User name"),
    email: Optional[str] = Query(None, description="User email"),
) -> UserResponse:
    """
    Get user data by ID, name, or email.

    Roles allowed: agency_owner, ops_admin, project_manager (for team members on their projects).

    Errors:
    401: Not authenticated (handled by get_current_user)
    403: Insufficient permissions
    404: User not found
    """
    if not id and not name and not email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one identifier (id, name, or email) must be provided",
        )

    # Base query
    query_str = "SELECT id, email, name, role, job_title, weekly_capacity, avatar FROM users WHERE "
    params = {}

    if id:
        query_str += "id = :id"
        params["id"] = id
    elif email:
        query_str += "email = :email"
        params["email"] = email
    elif name:
        query_str += "name = :name"
        params["name"] = name

    result = db.execute(text(query_str), params)
    row = result.fetchone()

    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )

    target_user = {
        "id": row[0],
        "email": row[1],
        "name": row[2],
        "role": row[3],
        "job_title": row[4],
        "weekly_capacity": row[5],
        "avatar": row[6],
    }

    # RBAC Check
    user_role = current_user["role"]
    user_id = current_user["user_id"]

    if user_role in ["agency_owner", "ops_admin"]:
        # Full access
        pass
    elif user_role == "project_manager":
        # PM can see their own data
        if target_user["id"] == user_id:
            pass
        else:
            # Check if the target user is on a project managed by this PM
            check_query = text("""
                SELECT 1 FROM projects p
                JOIN project_team_members ptm ON p.id = ptm.project_id
                WHERE p.project_manager_id = :pm_id AND ptm.user_id = :target_id
            """)
            check_result = db.execute(
                check_query, {"pm_id": user_id, "target_id": target_user["id"]}
            )
            if not check_result.fetchone():
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Insufficient permissions. You can only view yourself or users on your projects.",
                )
    else:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions"
        )

    return UserResponse(**target_user)


@router.get(
    "/",
    response_model=UserListResponse,
    summary="List users",
    description="List all users with optional filtering. Accessible by agency_owner and ops_admin.",
    openapi_extra={"x-user-stories": "Story 2.1 - Effort Estimation and Capacity Monitoring, Story 3.3 - Client Data Isolation"},
)
def list_users(
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    role: Optional[str] = Query(None, description="Filter by role"),
    search: Optional[str] = Query(None, description="Search by name or email"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
) -> UserListResponse:
    """
    List all users with pagination and optional filters.

    Roles allowed: agency_owner, ops_admin.

    Errors:
    401: Not authenticated (handled by get_current_user)
    403: Insufficient permissions
    """
    user_role = current_user["role"]
    if user_role not in ("agency_owner", "ops_admin", "project_manager"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions",
        )

    count_query = text("""
        SELECT COUNT(*)
        FROM users
        WHERE (:role IS NULL OR role = :role)
          AND (:search IS NULL OR name ILIKE '%' || :search || '%' OR email ILIKE '%' || :search || '%')
    """)

    data_query = text("""
        SELECT id, email, name, role, job_title, weekly_capacity
        FROM users
        WHERE (:role IS NULL OR role = :role)
          AND (:search IS NULL OR name ILIKE '%' || :search || '%' OR email ILIKE '%' || :search || '%')
        ORDER BY name
        LIMIT :page_size OFFSET :offset
    """)

    params = {
        "role": role,
        "search": search,
        "page_size": page_size,
        "offset": (page - 1) * page_size,
    }

    total = db.execute(count_query, {"role": role, "search": search}).scalar()
    rows = db.execute(data_query, params).fetchall()

    items = [
        UserListItem(
            id=row[0],
            email=row[1],
            name=row[2],
            role=row[3],
            job_title=row[4],
            weekly_capacity=row[5],
        )
        for row in rows
    ]

    return UserListResponse(items=items, total=total, page=page, page_size=page_size)

"""
Update user API endpoint.

This module provides an endpoint for updating user information.
Only agency_owner and ops_admin can access this endpoint.
"""

from typing import Annotated, Optional, List, Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, field_validator
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.db.dependencies import get_db

router = APIRouter(tags=["users"])


# Valid roles in the system
VALID_ROLES = ["agency_owner", "ops_admin", "project_manager", "team_member", "client"]


# Sentinel value to distinguish "not provided" from "explicitly None"
NOT_PROVIDED = object()


class UpdateUserRequest(BaseModel):
    """Request body for updating a user."""
    name: Optional[str] = None
    email: Optional[str] = None
    role: Optional[str] = None
    job_title: Optional[str] | object = NOT_PROVIDED
    weekly_capacity: Optional[int] = None

    @field_validator('name')
    @classmethod
    def name_not_empty(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and not v.strip():
            raise ValueError('name cannot be empty')
        return v.strip() if v else v

    @field_validator('role')
    @classmethod
    def valid_role(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and v not in VALID_ROLES:
            raise ValueError(f'role must be one of: {VALID_ROLES}')
        return v

    @field_validator('weekly_capacity')
    @classmethod
    def positive_capacity(cls, v: Optional[int]) -> Optional[int]:
        if v is not None and v <= 0:
            raise ValueError('weekly_capacity must be positive')
        return v

    @field_validator('job_title', mode='before')
    @classmethod
    def clean_job_title(cls, v: Any) -> Optional[str] | object:
        # Handle the sentinel value (field not provided)
        if v is NOT_PROVIDED:
            return NOT_PROVIDED
        # Handle None (explicitly clearing the field)
        if v is None:
            return None
        # Handle empty strings - treat as None (clearing the field)
        if isinstance(v, str):
            v = v.strip()
            return v if v else None
        return v


class UserResponse(BaseModel):
    """User data response model."""
    id: str
    email: str
    name: str
    role: str
    job_title: Optional[str] = None
    weekly_capacity: Optional[int] = None
    avatar: Optional[str] = None


@router.patch(
    "/{user_id}",
    response_model=UserResponse,
    summary="Update a user",
    description="Update a user's information. Only accessible by agency_owner and ops_admin.",
    openapi_extra={"x-user-stories": "Story 2.1 - Effort Estimation and Capacity Monitoring, Story 3.3 - Client Data Isolation"},
)
def update_user(
    user_id: str,
    request: UpdateUserRequest,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> UserResponse:
    """
    Update a user's information.

    Only agency_owner and ops_admin can access this endpoint.
    They can update any user including themselves.

    Args:
        user_id: The ID of the user to update.
        request: The fields to update.
        current_user: The authenticated user.
        db: Database session.

    Returns:
        UserResponse: The updated user data.

    Raises:
        HTTPException: 400 - No fields provided for update
        HTTPException: 401 - Not authenticated
        HTTPException: 403 - Insufficient permissions
        HTTPException: 404 - User not found
        HTTPException: 409 - Email already in use
    """
    # Check authorization - only agency_owner and ops_admin can update users
    user_role = current_user["role"]
    if user_role not in ("agency_owner", "ops_admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions. Only agency_owner and ops_admin can update users.",
        )

    # Check if at least one field is provided
    # Note: job_title uses a sentinel value, so we check if it was explicitly set
    has_job_title_update = request.job_title is not NOT_PROVIDED
    if not any([
        request.name is not None,
        request.email is not None,
        request.role is not None,
        has_job_title_update,
        request.weekly_capacity is not None,
    ]):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one field must be provided for update.",
        )

    # Check if user exists
    check_query = text("SELECT id FROM users WHERE id = :user_id")
    result = db.execute(check_query, {"user_id": user_id})
    if not result.fetchone():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )

    # Check for email uniqueness if email is being updated
    if request.email is not None:
        email_check = text("SELECT id FROM users WHERE email = :email AND id != :user_id")
        email_result = db.execute(email_check, {"email": request.email, "user_id": user_id})
        if email_result.fetchone():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email is already in use by another user.",
            )

    # Build dynamic update query
    update_fields = []
    params = {"user_id": user_id}

    if request.name is not None:
        update_fields.append("name = :name")
        params["name"] = request.name

    if request.email is not None:
        update_fields.append("email = :email")
        params["email"] = request.email

    if request.role is not None:
        update_fields.append("role = :role")
        params["role"] = request.role

    if request.job_title is not NOT_PROVIDED:
        update_fields.append("job_title = :job_title")
        params["job_title"] = request.job_title

    if request.weekly_capacity is not None:
        update_fields.append("weekly_capacity = :weekly_capacity")
        params["weekly_capacity"] = request.weekly_capacity

    # Execute update
    update_query = text(f"""
        UPDATE users 
        SET {', '.join(update_fields)}
        WHERE id = :user_id
    """)
    db.execute(update_query, params)
    db.commit()

    # Fetch updated user
    fetch_query = text("""
        SELECT id, email, name, role, job_title, weekly_capacity, avatar
        FROM users
        WHERE id = :user_id
    """)
    result = db.execute(fetch_query, {"user_id": user_id})
    row = result.fetchone()

    return UserResponse(
        id=row[0],
        email=row[1],
        name=row[2],
        role=row[3],
        job_title=row[4],
        weekly_capacity=row[5],
        avatar=row[6],
    )

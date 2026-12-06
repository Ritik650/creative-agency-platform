"""
Create user API endpoint.

This module provides an endpoint for creating new users.
Only agency_owner and ops_admin can access this endpoint.
"""

from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr, field_validator
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.auth.passwords import MAX_PASSWORD_BYTES, hash_password
from app.db.dependencies import get_db

router = APIRouter(tags=["users"])

VALID_ROLES = ["agency_owner", "ops_admin", "project_manager", "team_member", "client"]


class CreateUserRequest(BaseModel):
    email: EmailStr
    password: str
    name: str
    role: str
    weekly_capacity: Optional[int] = 48
    job_title: Optional[str] = None
    avatar: Optional[str] = None

    @field_validator("name")
    @classmethod
    def name_not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("name cannot be empty")
        return v.strip()

    @field_validator("role")
    @classmethod
    def valid_role(cls, v: str) -> str:
        if v not in VALID_ROLES:
            raise ValueError(f"role must be one of: {VALID_ROLES}")
        return v

    @field_validator("password")
    @classmethod
    def password_not_empty(cls, v: str) -> str:
        if not v or len(v) < 4:
            raise ValueError("password must be at least 4 characters")
        if len(v.encode("utf-8")) > MAX_PASSWORD_BYTES:
            raise ValueError("password must be at most 72 bytes")
        return v

    @field_validator("weekly_capacity")
    @classmethod
    def positive_capacity(cls, v: Optional[int]) -> Optional[int]:
        if v is not None and v <= 0:
            raise ValueError("weekly_capacity must be positive")
        return v


class UserResponse(BaseModel):
    id: str
    email: str
    name: str
    role: str
    job_title: Optional[str] = None
    weekly_capacity: Optional[int] = None
    avatar: Optional[str] = None


@router.post(
    "/",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create new user",
    description="Create a new user. Only agency_owner and ops_admin allowed.",
    openapi_extra={
        "x-user-stories": "Story 2.1 - Effort Estimation and Capacity Monitoring"
    },
)
def create_user(
    payload: CreateUserRequest,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> UserResponse:
    """
    Create a new user.

    Errors:
    401: Not authenticated
    403: Insufficient permissions
    409: Email already in use
    422: Validation error
    """
    if current_user["role"] not in ("agency_owner", "ops_admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only agency owners and ops admins can create users.",
        )

    duplicate = db.execute(
        text("SELECT 1 FROM users WHERE email = :email"),
        {"email": payload.email},
    ).fetchone()

    if duplicate:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A user with this email already exists.",
        )

    if payload.role != "team_member" and payload.job_title:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="job_title can only be set for team_member role.",
        )

    last_id = db.execute(
        text("""
        SELECT id FROM users
        ORDER BY id DESC
        LIMIT 1
    """)
    ).fetchone()

    if last_id:
        last_num = int(last_id[0].split("_")[1])
        new_id = f"usr_{str(last_num + 1).zfill(3)}"
    else:
        new_id = "usr_001"

    insert_query = text("""
        INSERT INTO users (id, email, password, name, role, weekly_capacity, job_title, avatar)
        VALUES (:id, :email, :password, :name, :role, :weekly_capacity, :job_title, :avatar)
        RETURNING id, email, name, role, weekly_capacity, job_title, avatar
    """)

    result = db.execute(
        insert_query,
        {
            "id": new_id,
            "email": payload.email,
            "password": hash_password(payload.password),
            "name": payload.name,
            "role": payload.role,
            "weekly_capacity": payload.weekly_capacity,
            "job_title": payload.job_title if payload.role == "team_member" else None,
            "avatar": payload.avatar,
        },
    )

    row = result.fetchone()
    db.commit()

    return UserResponse(
        id=row[0],
        email=row[1],
        name=row[2],
        role=row[3],
        weekly_capacity=row[4],
        job_title=row[5],
        avatar=row[6],
    )

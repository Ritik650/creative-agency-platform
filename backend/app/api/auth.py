"""
Authentication API endpoints.

This module provides endpoints for user authentication:
- Login with email/password
- Logout (clear auth cookie)
- Get current user info
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.auth.jwt import create_access_token
from app.auth.passwords import MAX_PASSWORD_BYTES, hash_password, verify_password
from app.auth.rate_limit import SlidingWindowLimiter
from app.db.config import settings
from app.db.dependencies import get_db

# Per client IP + email; protects the login form from password guessing.
login_limiter = SlidingWindowLimiter(limit=settings.LOGIN_RATE_LIMIT_PER_MINUTE, window_seconds=60)

router = APIRouter(prefix="/auth", tags=["auth"])


# Request/Response Models
class LoginRequest(BaseModel):
    """Login request with email and password."""
    email: str
    password: str


class UserInfo(BaseModel):
    """User information returned after successful login."""
    id: str
    email: str
    name: str
    role: str


class LoginResponse(BaseModel):
    """Response after successful login."""
    message: str
    user: UserInfo


class LogoutResponse(BaseModel):
    """Response after logout."""
    message: str


class CurrentUserResponse(BaseModel):
    """Response for current user endpoint."""
    id: str
    email: str
    name: str
    role: str


class UserProfileResponse(BaseModel):
    """Full profile response including job title, capacity, and avatar."""
    id: str
    email: str
    name: str
    role: str
    weekly_capacity: int
    job_title: str | None
    avatar: str | None


class ChangePasswordRequest(BaseModel):
    """Request body for changing password."""
    current_password: str
    new_password: str


class MessageResponse(BaseModel):
    """Generic message response."""
    message: str


@router.post(
    "/login",
    response_model=LoginResponse,
    summary="Login with email and password",
    description="Authenticate user with email and password. Returns user info and sets an httpOnly cookie with JWT token.",
    openapi_extra={"x-user-stories": "Story 3.3 - Client Data Isolation"},
)
def login(
    request: LoginRequest,
    response: Response,
    http_request: Request,
    db: Annotated[Session, Depends(get_db)],
) -> LoginResponse:
    """
    Login endpoint that accepts email and password.
    
    Validates credentials against the bcrypt hash stored in the database.
    Sets an httpOnly cookie with the JWT token on success.
    
    Args:
        request: Login request containing email and password.
        response: FastAPI response object for setting cookies.
        db: Database session dependency.
        
    Returns:
        LoginResponse: User info and success message.
        
    Raises:
        HTTPException: 401 Unauthorized if credentials are invalid.
    """
    client_ip = http_request.client.host if http_request.client else "unknown"
    if not login_limiter.allow(f"{client_ip}:{request.email.lower()}"):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many login attempts. Try again in a minute.",
        )

    # Query user by email using raw SQL
    from sqlalchemy import text
    result = db.execute(
        text("SELECT id, email, password, name, role FROM users WHERE email = :email"),
        {"email": request.email}
    )
    row = result.fetchone()
    
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    
    # Unpack row - order: id, email, password, name, role
    user_id, email, password, name, role = row
    
    if not verify_password(request.password, password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    
    # Create JWT token
    token_data = {"sub": user_id, "role": role}
    access_token = create_access_token(data=token_data)
    
    # Set httpOnly cookie
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        max_age=24 * 60 * 60,  # 24 hours in seconds
    )
    
    return LoginResponse(
        message="Login successful",
        user=UserInfo(
            id=user_id,
            email=email,
            name=name,
            role=role,
        ),
    )


@router.post(
    "/logout",
    response_model=LogoutResponse,
    summary="Logout and clear auth cookie",
    description="Clears the authentication cookie, effectively logging out the user.",
    openapi_extra={"x-user-stories": "Story 3.3 - Client Data Isolation"},
)
def logout(response: Response) -> LogoutResponse:
    """
    Logout endpoint that clears the auth cookie.
    
    Args:
        response: FastAPI response object for clearing cookies.
        
    Returns:
        LogoutResponse: Success message.
    """
    response.delete_cookie(key="access_token")
    
    return LogoutResponse(message="Logout successful")


@router.get(
    "/me",
    response_model=CurrentUserResponse,
    summary="Get current user info",
    description="Returns the currently authenticated user's information. Requires authentication.",
    openapi_extra={"x-user-stories": "Story 3.3 - Client Data Isolation"},
)
def get_me(
    user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> CurrentUserResponse:
    """
    Returns current user info.
    
    Requires authentication via the access_token cookie.
    
    Args:
        user: Current user from auth dependency.
        db: Database session dependency.
        
    Returns:
        CurrentUserResponse: Current user information.
        
    Raises:
        HTTPException: 401 Unauthorized if not authenticated.
        HTTPException: 404 Not Found if user doesn't exist in database.
    """
    from sqlalchemy import text
    
    result = db.execute(
        text("SELECT id, email, name, role FROM users WHERE id = :id"),
        {"id": user["user_id"]},
    )
    row = result.fetchone()
    
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    
    user_id, email, name, role = row
    
    return CurrentUserResponse(
        id=user_id,
        email=email,
        name=name,
        role=role,
    )


@router.get(
    "/profile",
    response_model=UserProfileResponse,
    summary="Get current user full profile",
    description="Returns the full profile of the authenticated user including job title, weekly capacity, and avatar.",
    openapi_extra={"x-user-stories": "Story 2.1 - Effort Estimation and Capacity Monitoring, Story 3.3 - Client Data Isolation"},
)
def get_profile(
    user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> UserProfileResponse:
    """
    Returns the full profile of the current user.

    Requires authentication via the access_token cookie.

    Args:
        user: Current user from auth dependency.
        db: Database session dependency.

    Returns:
        UserProfileResponse: Full user profile.

    Raises:
        HTTPException: 401 Unauthorized if not authenticated.
        HTTPException: 404 Not Found if user doesn't exist in database.
    """
    from sqlalchemy import text

    result = db.execute(
        text(
            "SELECT id, email, name, role, weekly_capacity, job_title, avatar "
            "FROM users WHERE id = :user_id"
        ),
        {"user_id": user["user_id"]},
    )
    row = result.fetchone()

    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    user_id, email, name, role, weekly_capacity, job_title, avatar = row

    return UserProfileResponse(
        id=user_id,
        email=email,
        name=name,
        role=role,
        weekly_capacity=weekly_capacity,
        job_title=job_title,
        avatar=avatar,
    )


@router.post(
    "/change-password",
    response_model=MessageResponse,
    summary="Change current user's password",
    description="Change the authenticated user's password by verifying the current password first.",
    openapi_extra={"x-user-stories": "Story 3.3 - Client Data Isolation"},
)
def change_password(
    request: ChangePasswordRequest,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> MessageResponse:
    """
    Change the current user's password.

    Requires authentication via the access_token cookie.

    Errors:
    401: Not authenticated (handled by get_current_user)
    400: Current password is incorrect
    400: New password must be at least 6 characters
    """
    from sqlalchemy import text

    if len(request.new_password) < 6:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New password must be at least 6 characters",
        )
    if len(request.new_password.encode("utf-8")) > MAX_PASSWORD_BYTES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New password must be at most 72 bytes",
        )

    result = db.execute(
        text("SELECT password FROM users WHERE id = :user_id"),
        {"user_id": current_user["user_id"]},
    )
    row = result.fetchone()

    if row is None or not verify_password(request.current_password, row[0]):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )

    db.execute(
        text("UPDATE users SET password = :new_password WHERE id = :user_id"),
        {"new_password": hash_password(request.new_password), "user_id": current_user["user_id"]},
    )
    db.commit()

    return MessageResponse(message="Password updated successfully")

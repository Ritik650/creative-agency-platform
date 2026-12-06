"""
Authentication dependencies for FastAPI.

This module provides dependency functions for authentication and authorization
that can be used in FastAPI route handlers.
"""

from typing import Annotated, Any, Callable

from fastapi import Cookie, Depends, HTTPException, status

from app.auth.jwt import decode_access_token


def get_current_user(
    token: Annotated[str | None, Cookie(alias="access_token")] = None,
) -> dict:
    """
    FastAPI dependency that extracts and validates the JWT from an httpOnly cookie.
    
    Args:
        token: The JWT token from the access_token cookie.
        
    Returns:
        dict: The decoded user information containing 'sub' (user_id) and 'role'.
        
    Raises:
        HTTPException: 401 Unauthorized if not authenticated or token is invalid.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    if token is None:
        raise credentials_exception
    
    payload = decode_access_token(token)
    
    if payload is None:
        raise credentials_exception
    
    # Ensure we have the required fields
    user_id: str = payload.get("sub")
    role: str = payload.get("role")
    
    if user_id is None or role is None:
        raise credentials_exception
    
    return {"user_id": user_id, "role": role}


def require_role(allowed_roles: list[str]) -> Callable:
    """
    Dependency factory for role-based access control.
    
    Returns a dependency that checks if the current user has one of the allowed roles.
    
    Args:
        allowed_roles: List of roles that are permitted to access the endpoint.
        
    Returns:
        A dependency function that validates the user's role.
        
    Example:
        ```python
        @router.post("/admin-only")
        def admin_endpoint(
            user = Depends(require_role(["agency_owner", "ops_admin"]))
        ):
            return {"message": "Admin access granted"}
        ```
    """
    def role_checker(user: dict = Depends(get_current_user)) -> dict:
        if user["role"] not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions",
            )
        return user
    
    return role_checker

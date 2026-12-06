"""
Unread notifications count API endpoint.

This module provides the endpoint for getting the count of unread
notifications for the current user, used for notification badge display.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.db.dependencies import get_db

router = APIRouter()


class UnreadCountResponse(BaseModel):
    """Response model for unread notifications count."""
    unreadCount: int
    byType: dict[str, int]


@router.get(
    "/unread-count",
    response_model=UnreadCountResponse,
    summary="Get unread notifications count",
    description="Get the count of unread notifications for the current user. Used for notification badge.",
    openapi_extra={"x-user-stories": "Story 3.3 - Client Data Isolation"},
)
def get_unread_count(
    user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> UnreadCountResponse:
    """
    Get the count of unread notifications for the current user.

    Requires authentication via the access_token cookie.

    Args:
        user: Current user from auth dependency.
        db: Database session dependency.

    Returns:
        UnreadCountResponse: Total unread count and breakdown by type.

    Raises:
        HTTPException: 401 Unauthorized if not authenticated.
    """
    from sqlalchemy import text

    # Get total unread count
    total_result = db.execute(
        text("SELECT COUNT(*) FROM notifications WHERE user_id = :user_id AND read = false"),
        {"user_id": user["user_id"]},
    )
    total_row = total_result.fetchone()
    total_unread = total_row[0] if total_row else 0

    # Get unread count by type
    type_result = db.execute(
        text("""
            SELECT type, COUNT(*) as count 
            FROM notifications 
            WHERE user_id = :user_id AND read = false 
            GROUP BY type
        """),
        {"user_id": user["user_id"]},
    )
    type_rows = type_result.fetchall()

    # Build byType dictionary
    by_type = {}
    for row in type_rows:
        notification_type, count = row
        by_type[notification_type] = count

    return UnreadCountResponse(
        unreadCount=total_unread,
        byType=by_type,
    )
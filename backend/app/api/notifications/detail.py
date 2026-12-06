"""
Notification detail API endpoint.

This module provides the endpoint for getting detailed information
about a specific notification by ID.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.db.dependencies import get_db

router = APIRouter()


class NotificationDetailResponse(BaseModel):
    """Response model for notification detail."""
    id: str
    userId: str
    type: str
    title: str
    message: str
    severity: str
    read: bool
    createdAt: str
    link: str | None


@router.get(
    "/{notification_id}",
    response_model=NotificationDetailResponse,
    summary="Get notification by ID",
    description="Retrieve detailed information about a specific notification.",
    openapi_extra={"x-user-stories": "Story 3.3 - Client Data Isolation"},
)
def get_notification_by_id(
    notification_id: str,
    user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> NotificationDetailResponse:
    """
    Get detailed information about a specific notification.

    Requires authentication via the access_token cookie.

    Args:
        notification_id: The ID of the notification to retrieve.
        user: Current user from auth dependency.
        db: Database session dependency.

    Returns:
        NotificationDetailResponse: Detailed notification information.

    Raises:
        HTTPException: 401 Unauthorized if not authenticated.
        HTTPException: 404 Not Found if notification doesn't exist or doesn't belong to user.
    """
    from sqlalchemy import text

    result = db.execute(
        text("""
            SELECT id, user_id, type, title, message, severity, read, created_at, link
            FROM notifications
            WHERE id = :notification_id AND user_id = :user_id
        """),
        {"notification_id": notification_id, "user_id": user["user_id"]},
    )
    row = result.fetchone()

    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found",
        )

    notif_id, user_id, notif_type, title, message, severity, read, created_at, link = row

    return NotificationDetailResponse(
        id=notif_id,
        userId=user_id,
        type=notif_type,
        title=title,
        message=message,
        severity=severity,
        read=read,
        createdAt=created_at.isoformat() + "Z",
        link=link,
    )
"""
Notifications list API endpoint.

This module provides the endpoint for getting all notifications
for the current user.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.db.dependencies import get_db

router = APIRouter()


class NotificationResponse(BaseModel):
    """Response model for a single notification."""
    id: str
    userId: str
    type: str
    title: str
    message: str
    severity: str
    read: bool
    createdAt: str
    link: str | None


class NotificationsListResponse(BaseModel):
    """Response model for notifications list."""
    notifications: list[NotificationResponse]


@router.get(
    "/",
    response_model=NotificationsListResponse,
    summary="Get all notifications for current user",
    description="Get all notifications for the current user, sorted by creation date (newest first).",
    openapi_extra={"x-user-stories": "Story 3.3 - Client Data Isolation"},
)
def get_notifications(
    user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> NotificationsListResponse:
    """
    Get all notifications for the current user.

    Requires authentication via the access_token cookie.

    Args:
        user: Current user from auth dependency.
        db: Database session dependency.

    Returns:
        NotificationsListResponse: List of notifications.

    Raises:
        HTTPException: 401 Unauthorized if not authenticated.
    """
    from sqlalchemy import text

    result = db.execute(
        text("""
            SELECT id, user_id, type, title, message, severity, read, created_at, link
            FROM notifications
            WHERE user_id = :user_id
            ORDER BY created_at DESC
        """),
        {"user_id": user["user_id"]},
    )
    rows = result.fetchall()

    notifications = []
    for row in rows:
        notif_id, user_id, notif_type, title, message, severity, read, created_at, link = row
        notifications.append(
            NotificationResponse(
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
        )

    return NotificationsListResponse(notifications=notifications)
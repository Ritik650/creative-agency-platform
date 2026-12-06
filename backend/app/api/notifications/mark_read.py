"""
Mark notification as read/unread API endpoint.

This module provides endpoints for marking notifications as read or unread,
including marking all notifications as read.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.db.dependencies import get_db

router = APIRouter()


class MarkReadRequest(BaseModel):
    """Request model for marking notification as read/unread."""
    read: bool


class MarkReadResponse(BaseModel):
    """Response model for marking notification as read/unread."""
    id: str
    read: bool
    message: str


class MarkAllReadResponse(BaseModel):
    """Response model for marking all notifications as read."""
    count: int
    message: str


@router.patch(
    "/{notification_id}/read",
    response_model=MarkReadResponse,
    summary="Mark notification as read/unread",
    description="Mark a specific notification as read or unread by ID.",
    openapi_extra={"x-user-stories": "Story 3.3 - Client Data Isolation"},
)
def mark_notification_read(
    notification_id: str,
    request: MarkReadRequest,
    user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> MarkReadResponse:
    """
    Mark a specific notification as read or unread.

    Requires authentication via the access_token cookie.

    Args:
        notification_id: The ID of the notification to update.
        request: Request body containing the read status.
        user: Current user from auth dependency.
        db: Database session dependency.

    Returns:
        MarkReadResponse: Confirmation with updated read status.

    Raises:
        HTTPException: 401 Unauthorized if not authenticated.
        HTTPException: 404 Not Found if notification doesn't exist or doesn't belong to user.
    """
    from sqlalchemy import text

    # First check if notification exists and belongs to user
    result = db.execute(
        text("""
            SELECT id FROM notifications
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

    # Update the read status
    db.execute(
        text("""
            UPDATE notifications
            SET read = :read
            WHERE id = :notification_id AND user_id = :user_id
        """),
        {"notification_id": notification_id, "user_id": user["user_id"], "read": request.read},
    )
    db.commit()

    status_text = "read" if request.read else "unread"
    return MarkReadResponse(
        id=notification_id,
        read=request.read,
        message=f"Notification marked as {status_text}",
    )


@router.post(
    "/mark-all-read",
    response_model=MarkAllReadResponse,
    summary="Mark all notifications as read",
    description="Mark all unread notifications for the current user as read.",
    openapi_extra={"x-user-stories": "Story 3.3 - Client Data Isolation"},
)
def mark_all_notifications_read(
    user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> MarkAllReadResponse:
    """
    Mark all notifications for the current user as read.

    Requires authentication via the access_token cookie.

    Args:
        user: Current user from auth dependency.
        db: Database session dependency.

    Returns:
        MarkAllReadResponse: Confirmation with count of updated notifications.

    Raises:
        HTTPException: 401 Unauthorized if not authenticated.
    """
    from sqlalchemy import text

    # Update all unread notifications for the user
    result = db.execute(
        text("""
            UPDATE notifications
            SET read = true
            WHERE user_id = :user_id AND read = false
        """),
        {"user_id": user["user_id"]},
    )
    db.commit()

    count = result.rowcount
    return MarkAllReadResponse(
        count=count,
        message=f"Marked {count} notification(s) as read",
    )
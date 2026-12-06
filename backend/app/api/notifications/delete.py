"""
Notification delete API endpoint.

This module provides the endpoint for deleting a specific notification by ID.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.db.dependencies import get_db

router = APIRouter()


class DeleteNotificationResponse(BaseModel):
    """Response model for notification deletion."""
    id: str
    message: str


@router.delete(
    "/{notification_id}",
    response_model=DeleteNotificationResponse,
    summary="Delete notification by ID",
    description="Delete a specific notification by ID.",
    openapi_extra={"x-user-stories": "Story 3.3 - Client Data Isolation"},
)
def delete_notification_by_id(
    notification_id: str,
    user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> DeleteNotificationResponse:
    """
    Delete a specific notification by ID.

    Requires authentication via the access_token cookie.

    Args:
        notification_id: The ID of the notification to delete.
        user: Current user from auth dependency.
        db: Database session dependency.

    Returns:
        DeleteNotificationResponse: Confirmation of deletion.

    Raises:
        HTTPException: 401 Unauthorized if not authenticated.
        HTTPException: 404 Not Found if notification doesn't exist or doesn't belong to user.
    """
    from sqlalchemy import text

    # First check if notification exists and belongs to user
    result = db.execute(
        text("""
            SELECT id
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

    # Delete the notification
    db.execute(
        text("""
            DELETE FROM notifications
            WHERE id = :notification_id AND user_id = :user_id
        """),
        {"notification_id": notification_id, "user_id": user["user_id"]},
    )
    db.commit()

    return DeleteNotificationResponse(
        id=notification_id,
        message="Notification deleted successfully",
    )
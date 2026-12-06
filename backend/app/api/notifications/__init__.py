"""
Notifications API router.

This module provides the router for notification-related endpoints.
It aggregates all endpoints within the notifications module.
"""

from fastapi import APIRouter

from app.api.notifications.delete import router as delete_router
from app.api.notifications.detail import router as detail_router
from app.api.notifications.list import router as list_router
from app.api.notifications.mark_read import router as mark_read_router
from app.api.notifications.unread_count import router as unread_count_router

router = APIRouter(prefix="/notifications", tags=["notifications"])

# Include all sub-routers
router.include_router(unread_count_router)
router.include_router(list_router)
router.include_router(detail_router)
router.include_router(mark_read_router)
router.include_router(delete_router)

__all__ = ["router"]

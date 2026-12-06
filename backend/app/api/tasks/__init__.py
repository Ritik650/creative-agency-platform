"""
Tasks API router.

This module provides the router for task-related endpoints.
"""

from fastapi import APIRouter

from app.api.tasks.activity import router as activity_router
from app.api.tasks.comments import router as comments_router
from app.api.tasks.create import router as create_router
from app.api.tasks.delete import router as delete_router
from app.api.tasks.deliverables import router as deliverables_router
from app.api.tasks.detail import router as detail_router
from app.api.tasks.list import router as list_router
from app.api.tasks.milestone_tasks import router as milestone_tasks_router
from app.api.tasks.update import router as update_router

router = APIRouter(prefix="/tasks", tags=["tasks"])
router.include_router(list_router)
router.include_router(create_router)
router.include_router(detail_router)
router.include_router(update_router)
router.include_router(delete_router)
router.include_router(comments_router)
router.include_router(activity_router)
router.include_router(deliverables_router)
router.include_router(milestone_tasks_router)

__all__ = ["router"]

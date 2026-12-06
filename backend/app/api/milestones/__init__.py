"""
Milestones API router.

Provides endpoints for milestone management.
"""

from fastapi import APIRouter

from app.api.milestones.create import router as create_milestone_router
from app.api.milestones.milestone_detail import router as milestone_detail_router
from app.api.milestones.update import router as update_milestone_router
from app.api.milestones.user_milestones import router as user_milestones_router

router = APIRouter(prefix="/milestones", tags=["milestones"])

router.include_router(user_milestones_router)
router.include_router(milestone_detail_router)
router.include_router(create_milestone_router)
router.include_router(update_milestone_router)

__all__ = ["router"]

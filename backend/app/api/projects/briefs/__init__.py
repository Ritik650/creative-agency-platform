"""
Briefs API router.

This module provides the router for brief-related endpoints.
It aggregates all endpoints within the briefs module.
"""

from fastapi import APIRouter

from app.api.projects.briefs.approve import router as approve_router
from app.api.projects.briefs.create import router as create_router
from app.api.projects.briefs.reject import router as reject_router
from app.api.projects.briefs.revision import router as revision_router
from app.api.projects.briefs.submit import router as submit_router
from app.api.projects.briefs.update import router as update_router

router = APIRouter()

# Include all sub-routers
router.include_router(create_router)
router.include_router(update_router)
router.include_router(submit_router)
router.include_router(approve_router)
router.include_router(reject_router)
router.include_router(revision_router)

__all__ = ["router"]
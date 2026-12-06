"""
Deliverables sub-router for project-specific deliverable operations.

Provides endpoints for:
- GET    /{project_id}/deliverables/{deliverable_id} — Get deliverable detail
- POST   /{project_id}/deliverables/{deliverable_id}/versions — Upload new version
- POST   /{project_id}/deliverables/{deliverable_id}/versions/{version}/approve-agency
- POST   /{project_id}/deliverables/{deliverable_id}/versions/{version}/approve-client
- GET    /{project_id}/deliverables/{deliverable_id}/versions/{version}/comments
- POST   /{project_id}/deliverables/{deliverable_id}/versions/{version}/comments
"""

from fastapi import APIRouter

from app.api.projects.deliverables.approvals import router as approvals_router
from app.api.projects.deliverables.comments import router as comments_router
from app.api.projects.deliverables.detail import router as detail_router
from app.api.projects.deliverables.versions import router as versions_router

router = APIRouter()

router.include_router(detail_router)
router.include_router(versions_router)
router.include_router(approvals_router)
router.include_router(comments_router)

__all__ = ["router"]
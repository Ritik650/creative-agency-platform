"""
Breadcrumbs API module.

Provides endpoints for breadcrumb name lookups:
- GET /api/breadcrumbs/lookup — Get names for multiple entity IDs
"""

from fastapi import APIRouter

from app.api.breadcrumbs.lookup import router as lookup_router

router = APIRouter(prefix="/breadcrumbs", tags=["breadcrumbs"])

router.include_router(lookup_router)

__all__ = ["router"]

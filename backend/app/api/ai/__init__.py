"""
AI API router.

- GET  /api/ai/status        is the brief assistant available for this user
- POST /api/ai/brief-draft   client email -> structured brief draft
"""

from fastapi import APIRouter

from app.api.ai.brief_draft import router as brief_draft_router
from app.api.ai.status import router as status_router

router = APIRouter(prefix="/ai", tags=["ai"])

router.include_router(status_router)
router.include_router(brief_draft_router)

__all__ = ["router"]

"""
Budgets API module.

Provides endpoints for managing budget requests:
- List budgets accessible to the current user
- Get budget details with line items
- Create new budget requests
- Approve/reject budget requests
"""

from fastapi import APIRouter

from app.api.budgets.approve import router as approve_router
from app.api.budgets.create import router as create_router
from app.api.budgets.detail import router as detail_router
from app.api.budgets.list import router as list_router
from app.api.budgets.reject import router as reject_router

router = APIRouter(prefix="/budgets", tags=["budgets"])

router.include_router(list_router)
router.include_router(detail_router)
router.include_router(create_router)
router.include_router(approve_router)
router.include_router(reject_router)

__all__ = ["router"]

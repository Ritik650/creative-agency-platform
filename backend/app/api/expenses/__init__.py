"""
Expenses API module.

Provides endpoints for managing expenses:
- POST /api/expenses — Create a new expense
- POST /api/expenses/{expense_id}/verify — Verify an expense
- POST /api/expenses/{expense_id}/dispute — Dispute an expense
"""

from fastapi import APIRouter

from app.api.expenses.create import router as create_router
from app.api.expenses.dispute import router as dispute_router
from app.api.expenses.verify import router as verify_router

router = APIRouter(prefix="/expenses", tags=["expenses"])

router.include_router(create_router)
router.include_router(verify_router)
router.include_router(dispute_router)

__all__ = ["router"]

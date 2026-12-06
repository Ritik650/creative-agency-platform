"""
Timesheets API module.

Provides endpoints for managing timesheet entries:
- GET /api/timesheets/user — Get current user's timesheets
- GET /api/timesheets/pending-approval — Get timesheets pending approval
- POST /api/timesheets — Create a new timesheet entry
- POST /api/timesheets/{id}/submit — Submit a draft timesheet
- POST /api/timesheets/{id}/approve — Approve a submitted timesheet
- POST /api/timesheets/{id}/reject — Reject a submitted timesheet
- GET /api/timesheets/{id} — Get single timesheet details
"""

from fastapi import APIRouter

from app.api.timesheets.approve import router as approve_router
from app.api.timesheets.create import router as create_router
from app.api.timesheets.detail import router as detail_router
from app.api.timesheets.pending_approvals import router as pending_approvals_router
from app.api.timesheets.reject import router as reject_router
from app.api.timesheets.submit import router as submit_router
from app.api.timesheets.user_timesheets import router as user_timesheets_router

router = APIRouter(prefix="/timesheets", tags=["timesheets"])

router.include_router(user_timesheets_router)
router.include_router(pending_approvals_router)
router.include_router(create_router)
router.include_router(submit_router)
router.include_router(approve_router)
router.include_router(reject_router)
router.include_router(detail_router)

__all__ = ["router"]

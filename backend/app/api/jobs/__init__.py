"""
Background jobs API router.

- POST /api/jobs/run     run due jobs now (cron trigger, needs X-Cron-Secret)
- GET  /api/jobs         recent jobs (agency_owner, ops_admin)
"""

from fastapi import APIRouter

from app.api.jobs.list import router as list_router
from app.api.jobs.run import router as run_router

router = APIRouter(prefix="/jobs", tags=["jobs"])

router.include_router(run_router)
router.include_router(list_router)

__all__ = ["router"]

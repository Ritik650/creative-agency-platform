"""
API module for FastAPI routers.

This module aggregates all API routers and provides a single
router to be included in the main FastAPI application.
"""

from fastapi import APIRouter

from app.api.ai import router as ai_router
from app.api.auth import router as auth_router
from app.api.breadcrumbs import router as breadcrumbs_router
from app.api.budgets import router as budgets_router
from app.api.clients import router as clients_router
from app.api.expenses import router as expenses_router
from app.api.jobs import router as jobs_router
from app.api.milestones import router as milestones_router
from app.api.notifications import router as notifications_router
from app.api.projects import router as projects_router
from app.api.tasks import router as tasks_router
from app.api.teams import router as teams_router
from app.api.timesheets import router as timesheets_router
from app.api.users import router as users_router

# Main API router that includes all sub-routers
api_router = APIRouter(prefix="/api")

# Include all routers
api_router.include_router(auth_router)
api_router.include_router(users_router)
api_router.include_router(clients_router)
api_router.include_router(notifications_router)
api_router.include_router(projects_router)
api_router.include_router(teams_router)
api_router.include_router(tasks_router)
api_router.include_router(budgets_router)
api_router.include_router(expenses_router)
api_router.include_router(breadcrumbs_router)
api_router.include_router(milestones_router)
api_router.include_router(timesheets_router)
api_router.include_router(jobs_router)
api_router.include_router(ai_router)

__all__ = ["api_router"]

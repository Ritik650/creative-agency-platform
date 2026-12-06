"""
Projects API router.

This module provides the router for project-related endpoints.
It aggregates all endpoints within the projects module.
"""

from fastapi import APIRouter

from app.api.projects.assignable_users import router as assignable_users_router
from app.api.projects.briefs import router as briefs_router
from app.api.projects.create.create import router as create_router
from app.api.projects.create.list import router as list_router
from app.api.projects.deliverables import router as deliverables_detail_router
from app.api.projects.project_activity import router as project_activity_router
from app.api.projects.project_briefs import router as project_briefs_router
from app.api.projects.project_budgets import router as project_budgets_router
from app.api.projects.project_create_deliverable import (
    router as project_create_deliverable_router,
)
from app.api.projects.project_deliverables import router as project_deliverables_router
from app.api.projects.project_detail import router as project_detail_router
from app.api.projects.project_expenses import router as project_expenses_router
from app.api.projects.project_milestones import router as project_milestones_router
from app.api.projects.project_tasks import router as project_tasks_router
from app.api.projects.project_timesheets import router as project_timesheets_router
from app.api.projects.team_capacity import router as team_capacity_router
from app.api.projects.update import router as update_router
from app.api.projects.user_projects import router as user_projects_router

router = APIRouter(prefix="/projects", tags=["projects"])

# Include all sub-routers
router.include_router(user_projects_router)
router.include_router(project_detail_router)
router.include_router(project_tasks_router)
router.include_router(update_router)
router.include_router(team_capacity_router)
router.include_router(project_milestones_router)
router.include_router(project_timesheets_router)
router.include_router(project_deliverables_router)
router.include_router(project_activity_router)
router.include_router(project_expenses_router)
router.include_router(project_budgets_router)
router.include_router(project_briefs_router)
router.include_router(briefs_router)
router.include_router(project_create_deliverable_router)
router.include_router(deliverables_detail_router)
router.include_router(create_router)
router.include_router(list_router)
router.include_router(assignable_users_router)

__all__ = ["router"]

"""
Teams API router.

This module provides the router for team-related endpoints.
It aggregates all endpoints within the teams module.
"""

from fastapi import APIRouter

from app.api.teams.member_detail import router as member_detail_router
from app.api.teams.member_projects import router as member_projects_router
from app.api.teams.member_tasks import router as member_tasks_router
from app.api.teams.team_members import router as team_members_router

router = APIRouter(prefix="/teams", tags=["teams"])

router.include_router(team_members_router)
router.include_router(member_detail_router)
router.include_router(member_tasks_router)
router.include_router(member_projects_router)

__all__ = ["router"]

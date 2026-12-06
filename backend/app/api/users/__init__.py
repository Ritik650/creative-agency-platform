"""
Users API router.

This module provides the router for user-related endpoints.
It aggregates all endpoints within the users module.
"""

from fastapi import APIRouter

from app.api.users.create import router as create_router
from app.api.users.update import router as update_router
from app.api.users.userdetails import router as userdetails_router

router = APIRouter(prefix="/users", tags=["users"])

router.include_router(create_router)
router.include_router(userdetails_router)
router.include_router(update_router)

__all__ = ["router"]

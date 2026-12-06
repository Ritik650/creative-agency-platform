"""
Clients API router.

This module provides the router for client-related endpoints.
It aggregates all endpoints within the clients module.
"""

from fastapi import APIRouter

from app.api.clients.client import router as clients_router

router = APIRouter(prefix="/clients", tags=["clients"])

# Include all sub-routers
router.include_router(clients_router)

__all__ = ["router"]
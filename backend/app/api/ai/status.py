"""Tells the frontend whether to show the AI brief assistant."""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.ai.brief_assistant import calls_today
from app.ai.providers import configured_provider
from app.ai.schemas import AIStatusResponse
from app.auth.dependencies import get_current_user
from app.db.config import settings
from app.db.dependencies import get_db

router = APIRouter()

BRIEF_ROLES = ("agency_owner", "ops_admin", "project_manager")


@router.get("/status", response_model=AIStatusResponse, summary="AI assistant availability")
def ai_status(
    user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> AIStatusResponse:
    provider = configured_provider()
    allowed = provider is not None and user["role"] in BRIEF_ROLES
    return AIStatusResponse(
        enabled=allowed,
        provider=provider.name if provider else "none",
        model=provider.model if provider else None,
        daily_limit=settings.AI_DAILY_LIMIT_PER_USER,
        used_today=calls_today(db, user["user_id"]) if allowed else None,
    )

"""Draft a project brief from a client's email with the configured LLM."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.ai.brief_assistant import calls_today, draft_brief
from app.ai.providers import LLMError, configured_provider
from app.ai.schemas import BriefDraftRequest, BriefDraftResponse
from app.auth.dependencies import require_role
from app.db.config import settings
from app.db.dependencies import get_db

router = APIRouter()


@router.post(
    "/brief-draft",
    response_model=BriefDraftResponse,
    summary="Draft a brief from a client email",
    description=(
        "Sends the text to the configured LLM with the brief schema, validates the result, "
        "checks supporting quotes against the text and returns a draft for the user to review. "
        "Nothing is saved to the brief."
    ),
)
def create_brief_draft(
    payload: BriefDraftRequest,
    user: Annotated[dict, Depends(require_role(["agency_owner", "ops_admin", "project_manager"]))],
    db: Annotated[Session, Depends(get_db)],
) -> BriefDraftResponse:
    provider = configured_provider()
    if provider is None:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="AI assistant is not configured")

    if payload.project_id:
        # Same access rule as brief creation: internal roles, existing project.
        row = db.execute(text("SELECT 1 FROM projects WHERE id = :id"), {"id": payload.project_id}).fetchone()
        if row is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    if calls_today(db, user["user_id"]) >= settings.AI_DAILY_LIMIT_PER_USER:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Daily AI limit reached ({settings.AI_DAILY_LIMIT_PER_USER} drafts). Try again tomorrow.",
        )

    try:
        return draft_brief(db, provider, payload.text, user["user_id"])
    except LLMError:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The AI provider could not produce a draft. Please try again or fill the brief manually.",
        )

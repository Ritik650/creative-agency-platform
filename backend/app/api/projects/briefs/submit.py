"""
Submit brief for approval endpoint.

POST /api/projects/{project_id}/briefs/{brief_id}/submit — Submit a brief for client approval
"""

from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.db.dependencies import get_db

router = APIRouter()


# =========================
# Schemas
# =========================


class SubmitBriefResponse(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)
    id: str
    project_id: str
    current_version: int
    status: str
    submitted_by: str
    submitted_by_name: str
    submitted_at: str
    updated_at: str


# =========================
# Endpoint
# =========================


@router.post(
    "/{project_id}/briefs/{brief_id}/submit",
    response_model=SubmitBriefResponse,
    summary="Submit brief for approval",
    description="Submit a brief for client approval.",
    openapi_extra={"x-user-stories": "Story 1.5 - Client Approval with Immutable Record"},
)
def submit_brief(
    project_id: str,
    brief_id: str,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> SubmitBriefResponse:
    role = current_user["role"]
    user_id = current_user["user_id"]

    # =========================
    # Project Exists
    # =========================
    project_row = db.execute(
        text("SELECT id FROM projects WHERE id = :pid"),
        {"pid": project_id},
    ).fetchone()

    if not project_row:
        raise HTTPException(status_code=404, detail="Project not found")

    # =========================
    # RBAC - Only internal roles can submit briefs
    # =========================
    if role not in ("agency_owner", "ops_admin", "project_manager"):
        raise HTTPException(
            status_code=403, detail="You don't have permission to submit briefs"
        )

    # =========================
    # Fetch Brief
    # =========================
    brief_row = db.execute(
        text("""
            SELECT id, project_id, current_version, status, created_at, updated_at
            FROM briefs
            WHERE id = :brief_id AND project_id = :project_id
        """),
        {"brief_id": brief_id, "project_id": project_id},
    ).fetchone()

    if not brief_row:
        raise HTTPException(status_code=404, detail="Brief not found")

    status = brief_row[3]

    # Can only submit draft or revision_requested briefs
    if status not in ("draft", "revision_requested"):
        raise HTTPException(
            status_code=400,
            detail=f"Cannot submit a brief with status '{status}'. Must be 'draft' or 'revision_requested'.",
        )

    # =========================
    # Update Brief
    # =========================
    now = datetime.now(timezone.utc)

    db.execute(
        text("""
            UPDATE briefs
            SET status = :new_status, submitted_by = :submitted_by, submitted_at = :submitted_at, updated_at = :updated_at
            WHERE id = :brief_id
        """),
        {
            "new_status": "pending_approval",
            "submitted_by": user_id,
            "submitted_at": now,
            "updated_at": now,
            "brief_id": brief_id,
        },
    )

    db.commit()

    # =========================
    # Fetch user name
    # =========================
    user_row = db.execute(
        text("SELECT name FROM users WHERE id = :uid"),
        {"uid": user_id},
    ).fetchone()
    user_name = user_row[0] if user_row else "Unknown"

    return SubmitBriefResponse(
        id=brief_id,
        project_id=project_id,
        current_version=brief_row[2],
        status="pending_approval",
        submitted_by=user_id,
        submitted_by_name=user_name,
        submitted_at=now.isoformat(),
        updated_at=now.isoformat(),
    )

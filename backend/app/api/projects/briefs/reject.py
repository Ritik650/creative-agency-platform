"""
Reject brief endpoint.

POST /api/projects/{project_id}/briefs/{brief_id}/reject — Reject a brief
"""

from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.db.dependencies import get_db

router = APIRouter()


# =========================
# Schemas
# =========================


class RejectBriefRequest(BaseModel):
    reason: str = ""


class RejectBriefResponse(BaseModel):
    id: str
    project_id: str
    current_version: int
    status: str
    updated_at: str


# =========================
# Endpoint
# =========================


@router.post(
    "/{project_id}/briefs/{brief_id}/reject",
    response_model=RejectBriefResponse,
    summary="Reject brief",
    description="Reject a brief that is pending approval.",
    openapi_extra={"x-user-stories": "Story 1.5 - Client Approval with Immutable Record"},
)
def reject_brief(
    project_id: str,
    brief_id: str,
    request: RejectBriefRequest,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> RejectBriefResponse:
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
    # RBAC - Only clients can reject briefs
    # =========================
    if role != "client":
        raise HTTPException(
            status_code=403, detail="Only clients can reject briefs"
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

    # Can only reject pending_approval briefs
    if status != "pending_approval":
        raise HTTPException(
            status_code=400,
            detail=f"Cannot reject a brief with status '{status}'. Must be 'pending_approval'.",
        )

    # =========================
    # Update Brief
    # =========================
    now = datetime.now(timezone.utc)

    db.execute(
        text("""
            UPDATE briefs
            SET status = :new_status, updated_at = :updated_at
            WHERE id = :brief_id
        """),
        {
            "new_status": "rejected",
            "updated_at": now,
            "brief_id": brief_id,
        },
    )

    db.commit()

    return RejectBriefResponse(
        id=brief_id,
        project_id=project_id,
        current_version=brief_row[2],
        status="rejected",
        updated_at=now.isoformat(),
    )
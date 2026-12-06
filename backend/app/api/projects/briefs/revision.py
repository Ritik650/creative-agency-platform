"""
Request revision endpoint.

POST /api/projects/{project_id}/briefs/{brief_id}/request-revision — Request revision on a brief
"""

from typing import Annotated
from datetime import datetime, timezone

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


class RequestRevisionRequest(BaseModel):
    changes_needed: str = ""


class RequestRevisionResponse(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)
    id: str
    project_id: str
    current_version: int
    status: str
    updated_at: str


# =========================
# Endpoint
# =========================


@router.post(
    "/{project_id}/briefs/{brief_id}/request-revision",
    response_model=RequestRevisionResponse,
    summary="Request revision",
    description="Request a revision on a brief that is pending approval.",
    openapi_extra={"x-user-stories": "Story 1.5 - Client Approval with Immutable Record"},
)
def request_revision(
    project_id: str,
    brief_id: str,
    request: RequestRevisionRequest,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> RequestRevisionResponse:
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
    # RBAC - Only clients can request revisions
    # =========================
    if role != "client":
        raise HTTPException(
            status_code=403, detail="Only clients can request revisions"
        )

    # =========================
    # Fetch Brief & Check Access
    # =========================
    # Fetch brief and also double-check if the user is the client for this project
    brief_row = db.execute(
        text("""
            SELECT b.id, b.project_id, b.current_version, b.status, b.created_at, b.updated_at
            FROM briefs b
            JOIN projects p ON b.project_id = p.id
            JOIN clients c ON p.client_id = c.id
            WHERE b.id = :brief_id 
            AND b.project_id = :project_id
            AND c.user_id = :user_id
        """),
        {"brief_id": brief_id, "project_id": project_id, "user_id": user_id},
    ).fetchone()

    if not brief_row:
        # If brief not found, it might either be missing OR the client doesn't have access
        # To be precise, let's check if the project/brief exists at all
        exists = db.execute(
            text("SELECT 1 FROM briefs WHERE id = :brief_id AND project_id = :project_id"),
            {"brief_id": brief_id, "project_id": project_id}
        ).fetchone()
        
        if not exists:
            raise HTTPException(status_code=404, detail="Brief not found")
        else:
            raise HTTPException(status_code=403, detail="You don't have access to this project's brief")

    status = brief_row[3]

    # Can only request revision on pending_approval briefs
    if status != "pending_approval":
        raise HTTPException(
            status_code=400,
            detail=f"Cannot request revision on a brief with status '{status}'. Must be 'pending_approval'.",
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
            "new_status": "revision_requested",
            "updated_at": now,
            "brief_id": brief_id,
        },
    )

    db.commit()

    return RequestRevisionResponse(
        id=brief_id,
        project_id=project_id,
        current_version=brief_row[2],
        status="revision_requested",
        updated_at=now.isoformat(),
    )

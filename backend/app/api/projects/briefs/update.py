"""
Update brief endpoint.

PUT /api/projects/{project_id}/briefs/{brief_id} — Update a brief version
"""

from datetime import datetime, timezone
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.db.dependencies import get_db

router = APIRouter()


# =========================
# Schemas
# =========================


class BriefVersionUpdate(BaseModel):
    content: Optional[str] = None
    objectives: Optional[str] = None
    target_audience: Optional[str] = None
    deliverables: Optional[list[str]] = None
    brand_guidelines: Optional[str] = None
    messaging: Optional[str] = None
    channels: Optional[list[str]] = None
    special_instructions: Optional[str] = None
    timeline: Optional[str] = None
    budget_notes: Optional[str] = None
    change_note: str = Field(..., description="Description of what changed")


class UpdateBriefRequest(BaseModel):
    content: str
    objectives: str
    target_audience: str
    deliverables: list[str] = Field(default_factory=list)
    brand_guidelines: str = ""
    messaging: str = ""
    channels: list[str] = Field(default_factory=list)
    special_instructions: str = ""
    timeline: str = ""
    budget_notes: str = ""
    change_note: str


class BriefVersionResponse(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)
    id: str
    brief_id: str
    version: int
    content: str
    objectives: str
    target_audience: str
    deliverables: list[str]
    brand_guidelines: str
    messaging: str
    channels: list[str]
    special_instructions: str
    timeline: str
    budget_notes: str
    updated_by: str
    updated_by_name: str
    updated_at: str
    change_note: str


class UpdateBriefResponse(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)
    id: str
    project_id: str
    current_version: int
    status: str
    created_at: str
    updated_at: str
    versions: list[BriefVersionResponse]


# =========================
# Endpoint
# =========================


@router.put(
    "/{project_id}/briefs/{brief_id}",
    response_model=UpdateBriefResponse,
    summary="Update a brief",
    description="Update the current version of a brief. Creates a new version.",
    openapi_extra={"x-user-stories": "Story 1.4 - Centralized Project Brief Documentation"},
)
def update_brief(
    project_id: str,
    brief_id: str,
    request: UpdateBriefRequest,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> UpdateBriefResponse:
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
    # RBAC - Only internal roles can update briefs
    # =========================
    if role not in ("agency_owner", "ops_admin", "project_manager"):
        raise HTTPException(
            status_code=403, detail="You don't have permission to update briefs"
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

    current_version = brief_row[2]
    status = brief_row[3]

    # Cannot update approved briefs
    if status == "approved":
        raise HTTPException(status_code=400, detail="Cannot update an approved brief")

    # =========================
    # Create New Version
    # =========================
    now = datetime.now(timezone.utc)
    new_version = current_version + 1
    version_id = f"bv_{brief_id}_{new_version}"

    db.execute(
        text("""
            INSERT INTO brief_versions (id, brief_id, version, content, objectives, target_audience, deliverables, brand_guidelines, messaging, channels, special_instructions, timeline, budget_notes, updated_by, updated_at, change_note)
            VALUES (:id, :brief_id, :version, :content, :objectives, :target_audience, :deliverables, :brand_guidelines, :messaging, :channels, :special_instructions, :timeline, :budget_notes, :updated_by, :updated_at, :change_note)
        """),
        {
            "id": version_id,
            "brief_id": brief_id,
            "version": new_version,
            "content": request.content,
            "objectives": request.objectives,
            "target_audience": request.target_audience,
            "deliverables": request.deliverables,
            "brand_guidelines": request.brand_guidelines,
            "messaging": request.messaging,
            "channels": request.channels,
            "special_instructions": request.special_instructions,
            "timeline": request.timeline,
            "budget_notes": request.budget_notes,
            "updated_by": user_id,
            "updated_at": now,
            "change_note": request.change_note,
        },
    )

    # =========================
    # Update Brief
    # =========================
    # Keep status as pending_approval if it was pending, otherwise set to draft
    new_status = status if status == "pending_approval" else "draft"

    db.execute(
        text("""
            UPDATE briefs
            SET current_version = :new_version, status = :new_status, updated_at = :updated_at
            WHERE id = :brief_id
        """),
        {
            "new_version": new_version,
            "new_status": new_status,
            "updated_at": now,
            "brief_id": brief_id,
        },
    )

    db.commit()

    # =========================
    # Fetch all versions
    # =========================
    version_rows = db.execute(
        text("""
            SELECT
                bv.id, bv.brief_id, bv.version,
                bv.content, bv.objectives, bv.target_audience,
                bv.deliverables, bv.brand_guidelines, bv.messaging,
                bv.channels, bv.special_instructions, bv.timeline,
                bv.budget_notes,
                bv.updated_by, COALESCE(uu.name, 'Unknown') AS updated_by_name,
                bv.updated_at, bv.change_note
            FROM brief_versions bv
            LEFT JOIN users uu ON bv.updated_by = uu.id
            WHERE bv.brief_id = :brief_id
            ORDER BY bv.version ASC
        """),
        {"brief_id": brief_id},
    ).fetchall()

    versions = [
        BriefVersionResponse(
            id=vr[0],
            brief_id=vr[1],
            version=vr[2],
            content=vr[3],
            objectives=vr[4],
            target_audience=vr[5],
            deliverables=vr[6] if vr[6] else [],
            brand_guidelines=vr[7],
            messaging=vr[8],
            channels=vr[9] if vr[9] else [],
            special_instructions=vr[10],
            timeline=vr[11],
            budget_notes=vr[12],
            updated_by=vr[13],
            updated_by_name=vr[14],
            updated_at=vr[15].isoformat() if vr[15] else "",
            change_note=vr[16],
        )
        for vr in version_rows
    ]

    return UpdateBriefResponse(
        id=brief_id,
        project_id=project_id,
        current_version=new_version,
        status=new_status,
        created_at=brief_row[4].isoformat() if brief_row[4] else "",
        updated_at=now.isoformat(),
        versions=versions,
    )

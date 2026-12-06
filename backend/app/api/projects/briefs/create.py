"""
Create brief endpoint.

POST /api/projects/{project_id}/briefs — Create a new brief for a project
"""

from datetime import datetime, timezone
from typing import Annotated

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


class BriefVersionCreate(BaseModel):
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
    change_note: str = "Initial brief created"


class CreateBriefRequest(BaseModel):
    version: BriefVersionCreate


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


class CreateBriefResponse(BaseModel):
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


@router.post(
    "/{project_id}/briefs",
    response_model=CreateBriefResponse,
    summary="Create a new brief",
    description="Create a new brief for a project with an initial version.",
    openapi_extra={"x-user-stories": "Story 1.4 - Centralized Project Brief Documentation"},
)
def create_brief(
    project_id: str,
    request: CreateBriefRequest,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> CreateBriefResponse:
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
    # RBAC - Only internal roles can create briefs
    # =========================
    if role not in ("agency_owner", "ops_admin", "project_manager"):
        raise HTTPException(
            status_code=403, detail="You don't have permission to create briefs"
        )

    # =========================
    # Check if brief already exists
    # =========================
    existing_brief = db.execute(
        text("SELECT id FROM briefs WHERE project_id = :project_id"),
        {"project_id": project_id},
    ).fetchone()

    if existing_brief:
        raise HTTPException(
            status_code=400, detail="A brief already exists for this project"
        )

    # =========================
    # Create Brief
    # =========================
    now = datetime.now(timezone.utc)
    brief_id = f"brf_{project_id.replace('prj_', '')}"
    version_id = f"bv_{brief_id}_1"

    db.execute(
        text("""
            INSERT INTO briefs (id, project_id, current_version, status, created_at, updated_at)
            VALUES (:id, :project_id, :current_version, :status, :created_at, :updated_at)
        """),
        {
            "id": brief_id,
            "project_id": project_id,
            "current_version": 1,
            "status": "draft",
            "created_at": now,
            "updated_at": now,
        },
    )

    # =========================
    # Create Brief Version
    # =========================
    db.execute(
        text("""
            INSERT INTO brief_versions (id, brief_id, version, content, objectives, target_audience, deliverables, brand_guidelines, messaging, channels, special_instructions, timeline, budget_notes, updated_by, updated_at, change_note)
            VALUES (:id, :brief_id, :version, :content, :objectives, :target_audience, :deliverables, :brand_guidelines, :messaging, :channels, :special_instructions, :timeline, :budget_notes, :updated_by, :updated_at, :change_note)
        """),
        {
            "id": version_id,
            "brief_id": brief_id,
            "version": 1,
            "content": request.version.content,
            "objectives": request.version.objectives,
            "target_audience": request.version.target_audience,
            "deliverables": request.version.deliverables,
            "brand_guidelines": request.version.brand_guidelines,
            "messaging": request.version.messaging,
            "channels": request.version.channels,
            "special_instructions": request.version.special_instructions,
            "timeline": request.version.timeline,
            "budget_notes": request.version.budget_notes,
            "updated_by": user_id,
            "updated_at": now,
            "change_note": request.version.change_note,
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

    # =========================
    # Build Response
    # =========================
    version_response = BriefVersionResponse(
        id=version_id,
        brief_id=brief_id,
        version=1,
        content=request.version.content,
        objectives=request.version.objectives,
        target_audience=request.version.target_audience,
        deliverables=request.version.deliverables,
        brand_guidelines=request.version.brand_guidelines,
        messaging=request.version.messaging,
        channels=request.version.channels,
        special_instructions=request.version.special_instructions,
        timeline=request.version.timeline,
        budget_notes=request.version.budget_notes,
        updated_by=user_id,
        updated_by_name=user_name,
        updated_at=now.isoformat(),
        change_note=request.version.change_note,
    )

    return CreateBriefResponse(
        id=brief_id,
        project_id=project_id,
        current_version=1,
        status="draft",
        created_at=now.isoformat(),
        updated_at=now.isoformat(),
        versions=[version_response],
    )

"""
Deliverable Versions API endpoint.

POST /api/projects/{project_id}/deliverables/{deliverable_id}/versions
Upload a new version for a deliverable.
"""

import uuid
from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.db.dependencies import get_db

router = APIRouter()


# =========================
# Schemas
# =========================


class UploadVersionRequest(BaseModel):
    """Request body for uploading a new deliverable version."""

    version: str = Field(..., min_length=1, max_length=10, description="Version string e.g. '2.0'")
    note: str = Field("", max_length=5000, description="Description of what changed")
    fileUrl: str = Field("", max_length=500, description="URL to the uploaded file")


class UploadVersionResponse(BaseModel):
    """Response after uploading a version."""

    id: str
    deliverableId: str
    version: str
    uploadedBy: str
    uploadedByName: str
    uploadedAt: str
    note: str
    fileUrl: str
    agencyApprovalStatus: str
    clientApprovalStatus: str


# =========================
# Helpers
# =========================


def _generate_id(prefix: str) -> str:
    """Generate a unique ID with the given prefix."""
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


# =========================
# Endpoint
# =========================


@router.post(
    "/{project_id}/deliverables/{deliverable_id}/versions",
    response_model=UploadVersionResponse,
    status_code=201,
    summary="Upload deliverable version",
    description="Upload a new version for a deliverable. Resets approval statuses to pending.",
    openapi_extra={"x-user-stories": "Story 2.2 - Sequential Deliverable Versioning"},
)
def upload_deliverable_version(
    project_id: str,
    deliverable_id: str,
    body: UploadVersionRequest,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> UploadVersionResponse:
    role = current_user["role"]
    user_id = current_user["user_id"]

    # =========================
    # RBAC — agency side or assigned user
    # =========================
    if role not in ("agency_owner", "ops_admin", "project_manager", "team_member"):
        raise HTTPException(
            status_code=403,
            detail="You don't have permission to upload versions",
        )

    # =========================
    # Verify deliverable exists in this project
    # =========================
    dlv_row = db.execute(
        text("""
            SELECT d.assigned_to, COALESCE(u.name, 'Unknown')
            FROM deliverables d
            LEFT JOIN users u ON d.assigned_to = u.id
            WHERE d.id = :did AND d.project_id = :pid
        """),
        {"did": deliverable_id, "pid": project_id},
    ).fetchone()

    if not dlv_row:
        raise HTTPException(status_code=404, detail="Deliverable not found")

    assigned_to = dlv_row[0]

    # Only the assigned user or agency staff can upload
    if role == "team_member" and user_id != assigned_to:
        raise HTTPException(
            status_code=403,
            detail="Only the assigned team member can upload versions",
        )

    # =========================
    # Check version doesn't already exist
    # =========================
    existing = db.execute(
        text(
            "SELECT 1 FROM deliverable_versions WHERE deliverable_id = :did AND version = :ver"
        ),
        {"did": deliverable_id, "ver": body.version.strip()},
    ).fetchone()

    if existing:
        raise HTTPException(
            status_code=409,
            detail=f"Version {body.version.strip()} already exists for this deliverable",
        )

    # =========================
    # Create Version
    # =========================
    version_id = _generate_id("dv")
    now = datetime.now(timezone.utc)

    db.execute(
        text("""
            INSERT INTO deliverable_versions
                (id, deliverable_id, version, uploaded_by, uploaded_at, note, file_url,
                 agency_approval_status, client_approval_status)
            VALUES
                (:id, :did, :version, :uploaded_by, :uploaded_at, :note, :file_url,
                 'pending', 'pending')
        """),
        {
            "id": version_id,
            "did": deliverable_id,
            "version": body.version.strip(),
            "uploaded_by": user_id,
            "uploaded_at": now,
            "note": body.note.strip(),
            "file_url": body.fileUrl.strip(),
        },
    )

    # =========================
    # Update deliverable status to in_review
    # =========================
    db.execute(
        text("""
            UPDATE deliverables
            SET status = 'in_review'
            WHERE id = :did
        """),
        {"did": deliverable_id},
    )

    db.commit()

    uploader_name = db.execute(
        text("SELECT COALESCE(name, 'Unknown') FROM users WHERE id = :uid"),
        {"uid": user_id},
    ).fetchone()

    return UploadVersionResponse(
        id=version_id,
        deliverableId=deliverable_id,
        version=body.version.strip(),
        uploadedBy=user_id,
        uploadedByName=uploader_name[0] if uploader_name else "Unknown",
        uploadedAt=now.isoformat(),
        note=body.note.strip(),
        fileUrl=body.fileUrl.strip(),
        agencyApprovalStatus="pending",
        clientApprovalStatus="pending",
    )
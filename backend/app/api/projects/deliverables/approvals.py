"""
Deliverable Approvals API endpoints.

POST /api/projects/{project_id}/deliverables/{deliverable_id}/versions/{version}/approve-agency
POST /api/projects/{project_id}/deliverables/{deliverable_id}/versions/{version}/approve-client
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


class ApprovalResponse(BaseModel):
    """Response after an approval action."""

    deliverableId: str
    version: str
    agencyApprovalStatus: str
    clientApprovalStatus: str
    currentVersion: str
    status: str


# =========================
# Endpoint: Agency Approval
# =========================


@router.post(
    "/{project_id}/deliverables/{deliverable_id}/versions/{version}/approve-agency",
    response_model=ApprovalResponse,
    summary="Approve deliverable version (agency)",
    description="Agency-side approval for a deliverable version.",
    openapi_extra={"x-user-stories": "Story 1.5 - Client Approval with Immutable Record, Story 2.2 - Sequential Deliverable Versioning"},
)
def approve_agency(
    project_id: str,
    deliverable_id: str,
    version: str,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ApprovalResponse:
    role = current_user["role"]
    user_id = current_user["user_id"]

    # =========================
    # RBAC — only agency_owner or project_manager
    # =========================
    if role not in ("agency_owner", "project_manager"):
        raise HTTPException(
            status_code=403,
            detail="Only agency owner or project manager can approve (agency side)",
        )

    # =========================
    # Verify deliverable exists in project
    # =========================
    dlv_row = db.execute(
        text("SELECT 1 FROM deliverables WHERE id = :did AND project_id = :pid"),
        {"did": deliverable_id, "pid": project_id},
    ).fetchone()

    if not dlv_row:
        raise HTTPException(status_code=404, detail="Deliverable not found")

    # =========================
    # Get version
    # =========================
    ver_row = db.execute(
        text("""
            SELECT agency_approval_status, client_approval_status
            FROM deliverable_versions
            WHERE deliverable_id = :did AND version = :ver
        """),
        {"did": deliverable_id, "ver": version},
    ).fetchone()

    if not ver_row:
        raise HTTPException(status_code=404, detail="Version not found")

    if ver_row[0] == "approved":
        raise HTTPException(status_code=409, detail="Agency already approved this version")

    # =========================
    # Approve
    # =========================
    now = datetime.now(timezone.utc)

    db.execute(
        text("""
            UPDATE deliverable_versions
            SET agency_approval_status = 'approved',
                agency_approved_by = :uid,
                agency_approved_at = :now
            WHERE deliverable_id = :did AND version = :ver
        """),
        {"uid": user_id, "now": now, "did": deliverable_id, "ver": version},
    )

    # Check if client already approved — if so, make this version current
    client_status = ver_row[1]
    new_current_version = ""
    new_status = "in_review"

    if client_status == "approved":
        db.execute(
            text("""
                UPDATE deliverables
                SET current_version = :ver, status = 'approved'
                WHERE id = :did
            """),
            {"ver": version, "did": deliverable_id},
        )
        new_current_version = version
        new_status = "approved"
    else:
        # Get current version from deliverable
        curr = db.execute(
            text("SELECT current_version, status FROM deliverables WHERE id = :did"),
            {"did": deliverable_id},
        ).fetchone()
        new_current_version = curr[0]
        new_status = curr[1]

    db.commit()

    return ApprovalResponse(
        deliverableId=deliverable_id,
        version=version,
        agencyApprovalStatus="approved",
        clientApprovalStatus=client_status,
        currentVersion=new_current_version,
        status=new_status,
    )


# =========================
# Endpoint: Client Approval
# =========================


@router.post(
    "/{project_id}/deliverables/{deliverable_id}/versions/{version}/approve-client",
    response_model=ApprovalResponse,
    summary="Approve deliverable version (client)",
    description="Client approval for a deliverable version.",
    openapi_extra={"x-user-stories": "Story 1.5 - Client Approval with Immutable Record, Story 2.2 - Sequential Deliverable Versioning"},
)
def approve_client(
    project_id: str,
    deliverable_id: str,
    version: str,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ApprovalResponse:
    role = current_user["role"]
    user_id = current_user["user_id"]

    # =========================
    # RBAC — only client
    # =========================
    if role != "client":
        raise HTTPException(
            status_code=403,
            detail="Only client can approve (client side)",
        )

    # =========================
    # Verify deliverable exists in project and user has access
    # =========================
    dlv_row = db.execute(
        text("""
            SELECT 1 FROM deliverables d
            JOIN projects p ON d.project_id = p.id
            WHERE d.id = :did AND d.project_id = :pid
            AND p.client_id IN (SELECT id FROM clients WHERE user_id = :uid)
        """),
        {"did": deliverable_id, "pid": project_id, "uid": user_id},
    ).fetchone()

    if not dlv_row:
        raise HTTPException(status_code=404, detail="Deliverable not found")

    # =========================
    # Get version
    # =========================
    ver_row = db.execute(
        text("""
            SELECT agency_approval_status, client_approval_status
            FROM deliverable_versions
            WHERE deliverable_id = :did AND version = :ver
        """),
        {"did": deliverable_id, "ver": version},
    ).fetchone()

    if not ver_row:
        raise HTTPException(status_code=404, detail="Version not found")

    if ver_row[1] == "approved":
        raise HTTPException(status_code=409, detail="Client already approved this version")

    # =========================
    # Approve
    # =========================
    now = datetime.now(timezone.utc)

    db.execute(
        text("""
            UPDATE deliverable_versions
            SET client_approval_status = 'approved',
                client_approved_by = :uid,
                client_approved_at = :now
            WHERE deliverable_id = :did AND version = :ver
        """),
        {"uid": user_id, "now": now, "did": deliverable_id, "ver": version},
    )

    # Check if agency already approved — if so, make this version current
    agency_status = ver_row[0]
    new_current_version = ""
    new_status = "in_review"

    if agency_status == "approved":
        db.execute(
            text("""
                UPDATE deliverables
                SET current_version = :ver, status = 'approved'
                WHERE id = :did
            """),
            {"ver": version, "did": deliverable_id},
        )
        new_current_version = version
        new_status = "approved"
    else:
        # Get current version from deliverable
        curr = db.execute(
            text("SELECT current_version, status FROM deliverables WHERE id = :did"),
            {"did": deliverable_id},
        ).fetchone()
        new_current_version = curr[0]
        new_status = curr[1]

    db.commit()

    return ApprovalResponse(
        deliverableId=deliverable_id,
        version=version,
        agencyApprovalStatus=agency_status,
        clientApprovalStatus="approved",
        currentVersion=new_current_version,
        status=new_status,
    )
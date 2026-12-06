"""
Project Briefs API endpoint.

GET /api/projects/{project_id}/briefs — Get the brief for a project
with its versions, attachments, and resolved user names.
"""

from typing import Annotated, Optional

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


class BriefAttachmentItem(BaseModel):
    id: str
    name: str
    type: str
    source: str
    url: str
    uploadedBy: str
    uploadedByName: str
    uploadedAt: str
    note: str


class BriefVersionItem(BaseModel):
    version: int
    content: str
    objectives: str
    targetAudience: str
    deliverables: list[str]
    brandGuidelines: str
    messaging: str
    channels: list[str]
    specialInstructions: str
    timeline: str
    budgetNotes: str
    attachments: list[BriefAttachmentItem]
    updatedBy: str
    updatedByName: str
    updatedAt: str
    changeNote: str


class BriefItem(BaseModel):
    id: str
    projectId: str
    currentVersion: int
    status: str
    submittedBy: Optional[str] = None
    submittedByName: Optional[str] = None
    submittedAt: Optional[str] = None
    approvedBy: Optional[str] = None
    approvedByName: Optional[str] = None
    approvedAt: Optional[str] = None
    approvalDeadline: Optional[str] = None
    reviewDeadline: Optional[str] = None
    createdAt: str
    updatedAt: str
    versions: list[BriefVersionItem]


class ProjectBriefsResponse(BaseModel):
    brief: Optional[BriefItem] = None


# =========================
# Endpoint
# =========================


@router.get(
    "/{project_id}/briefs",
    response_model=ProjectBriefsResponse,
    summary="Get project brief",
    description="Get the brief for a project with its versions, attachments, and resolved user names.",
    openapi_extra={"x-user-stories": "Story 1.4 - Centralized Project Brief Documentation, Story 1.5 - Client Approval with Immutable Record, Story 3.3 - Client Data Isolation"},
)
def get_project_briefs(
    project_id: str,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ProjectBriefsResponse:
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
    # RBAC
    # =========================
    if role not in ("agency_owner", "ops_admin"):
        has_access = False

        if role == "project_manager":
            has_access = (
                db.execute(
                    text(
                        "SELECT 1 FROM projects WHERE id = :pid AND project_manager_id = :uid"
                    ),
                    {"pid": project_id, "uid": user_id},
                ).fetchone()
                is not None
            )

        elif role == "team_member":
            has_access = (
                db.execute(
                    text(
                        "SELECT 1 FROM project_team_members WHERE project_id = :pid AND user_id = :uid"
                    ),
                    {"pid": project_id, "uid": user_id},
                ).fetchone()
                is not None
            )

        elif role == "client":
            has_access = (
                db.execute(
                    text("""
                        SELECT 1 FROM projects p
                        WHERE p.id = :pid
                        AND p.client_id IN (SELECT id FROM clients WHERE user_id = :uid)
                    """),
                    {"pid": project_id, "uid": user_id},
                ).fetchone()
                is not None
            )

        if not has_access:
            raise HTTPException(
                status_code=403, detail="You don't have access to this project"
            )

    # =========================
    # Fetch Brief
    # =========================
    brief_row = db.execute(
        text("""
            SELECT
                b.id, b.project_id, b.current_version, b.status,
                b.submitted_by, COALESCE(sb.name, '') AS submitted_by_name,
                b.submitted_at,
                b.approved_by, COALESCE(ab.name, '') AS approved_by_name,
                b.approved_at,
                b.approval_deadline, b.review_deadline,
                b.created_at, b.updated_at
            FROM briefs b
            LEFT JOIN users sb ON b.submitted_by = sb.id
            LEFT JOIN users ab ON b.approved_by = ab.id
            WHERE b.project_id = :project_id
        """),
        {"project_id": project_id},
    ).fetchone()

    if not brief_row:
        return ProjectBriefsResponse(brief=None)

    brief_id = brief_row[0]

    # =========================
    # Fetch Versions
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

    version_ids = [vr[0] for vr in version_rows]

    # =========================
    # Fetch Attachments (batch)
    # =========================
    attachments_by_version: dict[str, list[BriefAttachmentItem]] = {}
    if version_ids:
        placeholders = ", ".join(f":id_{i}" for i in range(len(version_ids)))
        attach_params = {f"id_{i}": vid for i, vid in enumerate(version_ids)}

        attach_rows = db.execute(
            text(f"""
                SELECT
                    ba.id, ba.version_id, ba.name, ba.type, ba.source,
                    ba.url, ba.uploaded_by,
                    COALESCE(uu.name, 'Unknown') AS uploaded_by_name,
                    ba.uploaded_at, ba.note
                FROM brief_attachments ba
                LEFT JOIN users uu ON ba.uploaded_by = uu.id
                WHERE ba.version_id IN ({placeholders})
                ORDER BY ba.uploaded_at ASC
            """),
            attach_params,
        ).fetchall()

        for ar in attach_rows:
            ver_id = ar[1]
            if ver_id not in attachments_by_version:
                attachments_by_version[ver_id] = []
            attachments_by_version[ver_id].append(
                BriefAttachmentItem(
                    id=ar[0],
                    name=ar[2],
                    type=ar[3],
                    source=ar[4],
                    url=ar[5],
                    uploadedBy=ar[6],
                    uploadedByName=ar[7],
                    uploadedAt=ar[8].isoformat() if ar[8] else "",
                    note=ar[9],
                )
            )

    # =========================
    # Build Response
    # =========================
    versions = [
        BriefVersionItem(
            version=vr[2],
            content=vr[3],
            objectives=vr[4],
            targetAudience=vr[5],
            deliverables=vr[6] if vr[6] else [],
            brandGuidelines=vr[7],
            messaging=vr[8],
            channels=vr[9] if vr[9] else [],
            specialInstructions=vr[10],
            timeline=vr[11],
            budgetNotes=vr[12],
            attachments=attachments_by_version.get(vr[0], []),
            updatedBy=vr[13],
            updatedByName=vr[14],
            updatedAt=vr[15].isoformat() if vr[15] else "",
            changeNote=vr[16],
        )
        for vr in version_rows
    ]

    brief = BriefItem(
        id=brief_row[0],
        projectId=brief_row[1],
        currentVersion=brief_row[2],
        status=brief_row[3],
        submittedBy=brief_row[4] or None,
        submittedByName=brief_row[5] or None,
        submittedAt=brief_row[6].isoformat() if brief_row[6] else None,
        approvedBy=brief_row[7] or None,
        approvedByName=brief_row[8] or None,
        approvedAt=brief_row[9].isoformat() if brief_row[9] else None,
        approvalDeadline=brief_row[10].isoformat() if brief_row[10] else None,
        reviewDeadline=brief_row[11].isoformat() if brief_row[11] else None,
        createdAt=brief_row[12].isoformat() if brief_row[12] else "",
        updatedAt=brief_row[13].isoformat() if brief_row[13] else "",
        versions=versions,
    )

    return ProjectBriefsResponse(brief=brief)

"""
Deliverable Detail API endpoint.

GET /api/projects/{project_id}/deliverables/{deliverable_id}
Returns a single deliverable with all its versions, resolved user names,
milestone title, and task title.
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


class DeliverableVersionItem(BaseModel):
    id: str
    deliverableId: str
    version: str
    uploadedBy: str
    uploadedByName: str
    uploadedAt: str
    note: str
    fileUrl: str
    agencyApprovalStatus: str
    agencyApprovedBy: Optional[str] = None
    agencyApprovedByName: Optional[str] = None
    agencyApprovedAt: Optional[str] = None
    clientApprovalStatus: str
    clientApprovedBy: Optional[str] = None
    clientApprovedByName: Optional[str] = None
    clientApprovedAt: Optional[str] = None


class DeliverableDetailResponse(BaseModel):
    id: str
    projectId: str
    milestoneId: str
    milestoneTitle: str
    taskId: str
    taskTitle: str
    title: str
    description: str
    assignedTo: str
    assignedToName: str
    status: str
    currentVersion: str
    approvedBy: Optional[str] = None
    approvedByName: Optional[str] = None
    approvedAt: Optional[str] = None
    versions: list[DeliverableVersionItem]


# =========================
# Endpoint
# =========================


@router.get(
    "/{project_id}/deliverables/{deliverable_id}",
    response_model=DeliverableDetailResponse,
    summary="Get deliverable detail",
    description="Get a single deliverable with all versions, resolved names, milestone and task info.",
    openapi_extra={"x-user-stories": "Story 2.2 - Sequential Deliverable Versioning, Story 3.3 - Client Data Isolation"},
)
def get_deliverable_detail(
    project_id: str,
    deliverable_id: str,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> DeliverableDetailResponse:
    role = current_user["role"]
    user_id = current_user["user_id"]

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
    # Fetch Deliverable
    # =========================
    row = db.execute(
        text("""
            SELECT
                d.id, d.project_id, d.milestone_id, d.task_id,
                d.title, d.description, d.assigned_to,
                COALESCE(au.name, 'Unassigned') AS assigned_to_name,
                d.status, d.current_version,
                d.approved_by, COALESCE(ap.name, '') AS approved_by_name,
                d.approved_at,
                COALESCE(m.title, '') AS milestone_title,
                COALESCE(t.title, '') AS task_title
            FROM deliverables d
            LEFT JOIN users au ON d.assigned_to = au.id
            LEFT JOIN users ap ON d.approved_by = ap.id
            LEFT JOIN milestones m ON d.milestone_id = m.id
            LEFT JOIN tasks t ON d.task_id = t.id
            WHERE d.id = :deliverable_id AND d.project_id = :project_id
        """),
        {"deliverable_id": deliverable_id, "project_id": project_id},
    ).fetchone()

    if not row:
        raise HTTPException(status_code=404, detail="Deliverable not found")

    # =========================
    # Fetch Versions
    # =========================
    version_rows = db.execute(
        text("""
            SELECT
                dv.id, dv.deliverable_id, dv.version,
                dv.uploaded_by, COALESCE(uu.name, 'Unknown') AS uploaded_by_name,
                dv.uploaded_at, dv.note, dv.file_url,
                dv.agency_approval_status,
                dv.agency_approved_by, COALESCE(au.name, '') AS agency_approved_by_name,
                dv.agency_approved_at,
                dv.client_approval_status,
                dv.client_approved_by, COALESCE(cu.name, '') AS client_approved_by_name,
                dv.client_approved_at
            FROM deliverable_versions dv
            LEFT JOIN users uu ON dv.uploaded_by = uu.id
            LEFT JOIN users au ON dv.agency_approved_by = au.id
            LEFT JOIN users cu ON dv.client_approved_by = cu.id
            WHERE dv.deliverable_id = :deliverable_id
            ORDER BY dv.uploaded_at ASC
        """),
        {"deliverable_id": deliverable_id},
    ).fetchall()

    versions = [
        DeliverableVersionItem(
            id=vr[0],
            deliverableId=vr[1],
            version=vr[2],
            uploadedBy=vr[3],
            uploadedByName=vr[4],
            uploadedAt=vr[5].isoformat() if vr[5] else "",
            note=vr[6],
            fileUrl=vr[7],
            agencyApprovalStatus=vr[8],
            agencyApprovedBy=vr[9] or None,
            agencyApprovedByName=vr[10] or None,
            agencyApprovedAt=vr[11].isoformat() if vr[11] else None,
            clientApprovalStatus=vr[12],
            clientApprovedBy=vr[13] or None,
            clientApprovedByName=vr[14] or None,
            clientApprovedAt=vr[15].isoformat() if vr[15] else None,
        )
        for vr in version_rows
    ]

    return DeliverableDetailResponse(
        id=row[0],
        projectId=row[1],
        milestoneId=row[2],
        taskId=row[3],
        title=row[4],
        description=row[5],
        assignedTo=row[6],
        assignedToName=row[7],
        status=row[8],
        currentVersion=row[9],
        approvedBy=row[10] or None,
        approvedByName=row[11] or None,
        approvedAt=row[12].isoformat() if row[12] else None,
        milestoneTitle=row[13],
        taskTitle=row[14],
        versions=versions,
    )
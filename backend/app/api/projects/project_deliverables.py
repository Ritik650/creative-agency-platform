"""
Project Deliverables API endpoint.

GET /api/projects/{projectId}/deliverables — Get all deliverables for a project
with their versions, including approval statuses and resolved user names.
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


class DeliverableItem(BaseModel):
    id: str
    projectId: str
    milestoneId: str
    taskId: str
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


class ProjectDeliverablesResponse(BaseModel):
    deliverables: list[DeliverableItem]


# =========================
# Endpoint
# =========================


@router.get(
    "/{project_id}/deliverables",
    response_model=ProjectDeliverablesResponse,
    summary="Get project deliverables",
    description="Get all deliverables for a project with their versions, approval statuses, and resolved user names.",
    openapi_extra={"x-user-stories": ["Story 2.2 - Sequential Deliverable Versioning", "Story 2.3 - Version-Specific Comment Association", "Story 1.5 - Client Approval with Immutable Record"]},
)
def get_project_deliverables(
    project_id: str,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ProjectDeliverablesResponse:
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
    # Fetch Deliverables
    # =========================
    rows = db.execute(
        text("""
            SELECT
                d.id, d.project_id, d.milestone_id, d.task_id,
                d.title, d.description, d.assigned_to,
                COALESCE(au.name, 'Unassigned') AS assigned_to_name,
                d.status, d.current_version,
                d.approved_by, COALESCE(ap.name, '') AS approved_by_name,
                d.approved_at
            FROM deliverables d
            LEFT JOIN users au ON d.assigned_to = au.id
            LEFT JOIN users ap ON d.approved_by = ap.id
            WHERE d.project_id = :project_id
            ORDER BY d.title ASC
        """),
        {"project_id": project_id},
    ).fetchall()

    deliverable_ids = [r[0] for r in rows]

    # =========================
    # Fetch Versions (batch)
    # =========================
    versions_by_dlv: dict[str, list[dict]] = {}
    if deliverable_ids:
        placeholders = ", ".join(f":id_{i}" for i in range(len(deliverable_ids)))
        version_params = {f"id_{i}": did for i, did in enumerate(deliverable_ids)}

        version_rows = db.execute(
            text(f"""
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
                WHERE dv.deliverable_id IN ({placeholders})
                ORDER BY dv.uploaded_at ASC
            """),
            version_params,
        ).fetchall()

        for vr in version_rows:
            dlv_id = vr[1]
            if dlv_id not in versions_by_dlv:
                versions_by_dlv[dlv_id] = []
            versions_by_dlv[dlv_id].append(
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
            )

    # =========================
    # Build Response
    # =========================
    deliverables = [
        DeliverableItem(
            id=r[0],
            projectId=r[1],
            milestoneId=r[2],
            taskId=r[3],
            title=r[4],
            description=r[5],
            assignedTo=r[6],
            assignedToName=r[7],
            status=r[8],
            currentVersion=r[9],
            approvedBy=r[10] or None,
            approvedByName=r[11] or None,
            approvedAt=r[12].isoformat() if r[12] else None,
            versions=versions_by_dlv.get(r[0], []),
        )
        for r in rows
    ]

    return ProjectDeliverablesResponse(deliverables=deliverables)

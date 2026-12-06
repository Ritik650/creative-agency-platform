"""
Task Deliverables API endpoint.

GET /api/tasks/{task_id}/deliverables — Get all deliverables for a task with versions
"""

from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.db.dependencies import get_db

router = APIRouter()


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


class TaskDeliverableItem(BaseModel):
    id: str
    projectId: str
    milestoneId: str
    milestoneTitle: str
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


class TaskDeliverablesResponse(BaseModel):
    deliverables: list[TaskDeliverableItem]


def _check_task_access(
    task_id: str,
    user_id: str,
    role: str,
    db: Session,
) -> str:
    task_row = db.execute(
        text("SELECT id, project_id, assigned_to FROM tasks WHERE id = :tid"),
        {"tid": task_id},
    ).fetchone()

    if not task_row:
        raise HTTPException(status_code=404, detail="Task not found")

    project_id = task_row[1]
    assigned_to = task_row[2]

    if role in ("agency_owner", "ops_admin"):
        return project_id

    has_access = False

    if role == "project_manager":
        result = db.execute(
            text(
                "SELECT 1 FROM projects WHERE id = :pid AND project_manager_id = :uid"
            ),
            {"pid": project_id, "uid": user_id},
        )
        has_access = result.fetchone() is not None

    elif role == "team_member":
        has_access = assigned_to == user_id

    elif role == "client":
        result = db.execute(
            text("""
                SELECT 1 FROM projects p
                WHERE p.id = :pid
                AND p.client_id IN (SELECT id FROM clients WHERE user_id = :uid)
            """),
            {"pid": project_id, "uid": user_id},
        )
        has_access = result.fetchone() is not None

    if not has_access:
        raise HTTPException(
            status_code=403, detail="You don't have access to this task"
        )

    return project_id


@router.get(
    "/{task_id}/deliverables",
    response_model=TaskDeliverablesResponse,
    summary="Get task deliverables",
    description="Get all deliverables for a task with their versions, approval statuses, and resolved user names.",
    openapi_extra={
        "x-user-stories": "Story 2.2 - Sequential Deliverable Versioning, Story 2.3 - Version-Specific Comment Association, Story 3.3 - Client Data Isolation"
    },
)
def get_task_deliverables(
    task_id: str,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> TaskDeliverablesResponse:
    role = current_user["role"]
    user_id = current_user["user_id"]

    _check_task_access(task_id, user_id, role, db)

    rows = db.execute(
        text("""
            SELECT
                d.id, d.project_id, d.milestone_id,
                COALESCE(m.title, '') AS milestone_title,
                d.title, d.description, d.assigned_to,
                COALESCE(au.name, 'Unassigned') AS assigned_to_name,
                d.status, d.current_version,
                d.approved_by, COALESCE(ap.name, '') AS approved_by_name,
                d.approved_at
            FROM deliverables d
            LEFT JOIN users au ON d.assigned_to = au.id
            LEFT JOIN users ap ON d.approved_by = ap.id
            LEFT JOIN milestones m ON d.milestone_id = m.id
            WHERE d.task_id = :task_id
            ORDER BY d.title ASC
        """),
        {"task_id": task_id},
    ).fetchall()

    deliverable_ids = [r[0] for r in rows]

    versions_by_dlv: dict[str, list[DeliverableVersionItem]] = {}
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

    deliverables = [
        TaskDeliverableItem(
            id=r[0],
            projectId=r[1],
            milestoneId=r[2],
            milestoneTitle=r[3],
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

    return TaskDeliverablesResponse(deliverables=deliverables)

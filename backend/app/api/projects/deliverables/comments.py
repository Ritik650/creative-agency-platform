"""
Deliverable Version Comments API endpoints.

GET  /api/projects/{project_id}/deliverables/{deliverable_id}/versions/{version}/comments
POST /api/projects/{project_id}/deliverables/{deliverable_id}/versions/{version}/comments
"""

import uuid
from datetime import datetime, timezone
from typing import Annotated, Optional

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


class CommentItem(BaseModel):
    id: str
    deliverableId: str
    deliverableVersion: str
    userId: str
    userName: str
    content: str
    createdAt: str
    parentId: Optional[str] = None


class GetCommentsResponse(BaseModel):
    comments: list[CommentItem]


class AddCommentRequest(BaseModel):
    """Request body for adding a comment."""

    content: str = Field(..., min_length=1, max_length=5000, description="Comment content")
    parentId: Optional[str] = Field(None, description="Parent comment ID for replies")


class AddCommentResponse(BaseModel):
    """Response after adding a comment."""

    id: str
    deliverableId: str
    deliverableVersion: str
    userId: str
    userName: str
    content: str
    createdAt: str
    parentId: Optional[str] = None


# =========================
# Helpers
# =========================


def _generate_id(prefix: str) -> str:
    """Generate a unique ID with the given prefix."""
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


# =========================
# RBAC Helper
# =========================


def _check_access(
    project_id: str,
    deliverable_id: str,
    user_id: str,
    role: str,
    db: Session,
) -> None:
    """Check user has access to this deliverable. Raises HTTPException if not."""
    # First verify deliverable exists in project
    dlv_row = db.execute(
        text("SELECT 1 FROM deliverables WHERE id = :did AND project_id = :pid"),
        {"did": deliverable_id, "pid": project_id},
    ).fetchone()

    if not dlv_row:
        raise HTTPException(status_code=404, detail="Deliverable not found")

    if role in ("agency_owner", "ops_admin"):
        return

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
# Endpoint: Get Comments
# =========================


@router.get(
    "/{project_id}/deliverables/{deliverable_id}/versions/{version}/comments",
    response_model=GetCommentsResponse,
    summary="Get version comments",
    description="Get all comments for a specific deliverable version, ordered by creation time.",
    openapi_extra={"x-user-stories": "Story 2.3 - Version-Specific Comment Association"},
)
def get_version_comments(
    project_id: str,
    deliverable_id: str,
    version: str,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> GetCommentsResponse:
    role = current_user["role"]
    user_id = current_user["user_id"]

    _check_access(project_id, deliverable_id, user_id, role, db)

    rows = db.execute(
        text("""
            SELECT
                c.id, c.deliverable_id, c.deliverable_version,
                c.user_id, COALESCE(u.name, 'Unknown') AS user_name,
                c.content, c.created_at, c.parent_id
            FROM comments c
            LEFT JOIN users u ON c.user_id = u.id
            WHERE c.deliverable_id = :did AND c.deliverable_version = :ver
            ORDER BY c.created_at ASC
        """),
        {"did": deliverable_id, "ver": version},
    ).fetchall()

    comments = [
        CommentItem(
            id=r[0],
            deliverableId=r[1],
            deliverableVersion=r[2],
            userId=r[3],
            userName=r[4],
            content=r[5],
            createdAt=r[6].isoformat() if r[6] else "",
            parentId=r[7] or None,
        )
        for r in rows
    ]

    return GetCommentsResponse(comments=comments)


# =========================
# Endpoint: Add Comment
# =========================


@router.post(
    "/{project_id}/deliverables/{deliverable_id}/versions/{version}/comments",
    response_model=AddCommentResponse,
    status_code=201,
    summary="Add version comment",
    description="Add a comment to a specific deliverable version. Supports threaded replies via parentId.",
    openapi_extra={"x-user-stories": "Story 2.3 - Version-Specific Comment Association"},
)
def add_version_comment(
    project_id: str,
    deliverable_id: str,
    version: str,
    body: AddCommentRequest,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> AddCommentResponse:
    role = current_user["role"]
    user_id = current_user["user_id"]

    _check_access(project_id, deliverable_id, user_id, role, db)

    # Validate parentId if provided
    if body.parentId:
        parent = db.execute(
            text("SELECT 1 FROM comments WHERE id = :pid"),
            {"pid": body.parentId},
        ).fetchone()
        if not parent:
            raise HTTPException(status_code=404, detail="Parent comment not found")

    # =========================
    # Create Comment
    # =========================
    comment_id = _generate_id("cmt")
    now = datetime.now(timezone.utc)

    db.execute(
        text("""
            INSERT INTO comments
                (id, deliverable_id, deliverable_version, user_id, content, created_at, parent_id)
            VALUES
                (:id, :did, :ver, :uid, :content, :created_at, :parent_id)
        """),
        {
            "id": comment_id,
            "did": deliverable_id,
            "ver": version,
            "uid": user_id,
            "content": body.content.strip(),
            "created_at": now,
            "parent_id": body.parentId,
        },
    )

    db.commit()

    user_name = db.execute(
        text("SELECT COALESCE(name, 'Unknown') FROM users WHERE id = :uid"),
        {"uid": user_id},
    ).fetchone()

    return AddCommentResponse(
        id=comment_id,
        deliverableId=deliverable_id,
        deliverableVersion=version,
        userId=user_id,
        userName=user_name[0] if user_name else "Unknown",
        content=body.content.strip(),
        createdAt=now.isoformat(),
        parentId=body.parentId,
    )
"""
Task Comments API endpoints.

GET  /api/tasks/{task_id}/comments — Get all comments for a task
POST /api/tasks/{task_id}/comments — Add a comment to a task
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


class TaskComment(BaseModel):
    id: str
    taskId: str
    userId: str
    userName: str
    content: str
    createdAt: str
    parentId: Optional[str] = None


class TaskCommentsResponse(BaseModel):
    comments: list[TaskComment]


class AddTaskCommentRequest(BaseModel):
    content: str = Field(
        ..., min_length=1, max_length=5000, description="Comment content"
    )
    parentId: Optional[str] = Field(None, description="Parent comment ID for replies")


class AddTaskCommentResponse(BaseModel):
    id: str
    taskId: str
    userId: str
    userName: str
    content: str
    createdAt: str
    parentId: Optional[str] = None


def _generate_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


def _check_task_access(
    task_id: str,
    user_id: str,
    role: str,
    db: Session,
) -> dict:
    task_row = db.execute(
        text("SELECT id, project_id, assigned_to FROM tasks WHERE id = :tid"),
        {"tid": task_id},
    ).fetchone()

    if not task_row:
        raise HTTPException(status_code=404, detail="Task not found")

    project_id = task_row[1]
    assigned_to = task_row[2]

    if role in ("agency_owner", "ops_admin"):
        return {"project_id": project_id}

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

    return {"project_id": project_id}


@router.get(
    "/{task_id}/comments",
    response_model=TaskCommentsResponse,
    summary="Get task comments",
    description="Get all comments for a specific task, ordered by creation time.",
    openapi_extra={
        "x-user-stories": "Story 2.3 - Version-Specific Comment Association"
    },
)
def get_task_comments(
    task_id: str,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> TaskCommentsResponse:
    role = current_user["role"]
    user_id = current_user["user_id"]

    _check_task_access(task_id, user_id, role, db)

    rows = db.execute(
        text("""
            SELECT
                c.id, c.task_id, c.user_id,
                COALESCE(u.name, 'Unknown') AS user_name,
                c.content, c.created_at, c.parent_id
            FROM comments c
            LEFT JOIN users u ON c.user_id = u.id
            WHERE c.task_id = :task_id
            ORDER BY c.created_at ASC
        """),
        {"task_id": task_id},
    ).fetchall()

    comments = [
        TaskComment(
            id=r[0],
            taskId=r[1],
            userId=r[2],
            userName=r[3],
            content=r[4],
            createdAt=r[5].isoformat() if r[5] else "",
            parentId=r[6] or None,
        )
        for r in rows
    ]

    return TaskCommentsResponse(comments=comments)


@router.post(
    "/{task_id}/comments",
    response_model=AddTaskCommentResponse,
    status_code=201,
    summary="Add task comment",
    description="Add a comment to a task. Supports threaded replies via parentId.",
    openapi_extra={
        "x-user-stories": "Story 2.3 - Version-Specific Comment Association"
    },
)
def add_task_comment(
    task_id: str,
    body: AddTaskCommentRequest,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> AddTaskCommentResponse:
    role = current_user["role"]
    user_id = current_user["user_id"]

    _check_task_access(task_id, user_id, role, db)

    if body.parentId:
        parent = db.execute(
            text("SELECT 1 FROM comments WHERE id = :pid AND task_id = :tid"),
            {"pid": body.parentId, "tid": task_id},
        ).fetchone()
        if not parent:
            raise HTTPException(status_code=404, detail="Parent comment not found")

    comment_id = _generate_id("cmt")
    now = datetime.now(timezone.utc)

    db.execute(
        text("""
            INSERT INTO comments
                (id, task_id, user_id, content, created_at, parent_id)
            VALUES
                (:id, :task_id, :uid, :content, :created_at, :parent_id)
        """),
        {
            "id": comment_id,
            "task_id": task_id,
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

    return AddTaskCommentResponse(
        id=comment_id,
        taskId=task_id,
        userId=user_id,
        userName=user_name[0] if user_name else "Unknown",
        content=body.content.strip(),
        createdAt=now.isoformat(),
        parentId=body.parentId,
    )

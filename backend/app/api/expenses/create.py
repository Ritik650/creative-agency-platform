"""
Create expense API endpoint.

POST /api/expenses — Create a new expense for a project.
"""

import uuid
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.db.dependencies import get_db

router = APIRouter()


class CreateExpenseRequest(BaseModel):
    projectId: str
    title: str
    category: str
    amount: float
    date: str
    notes: Optional[str] = None


class ExpenseResponse(BaseModel):
    id: str
    projectId: str
    title: str
    category: str
    amount: float
    date: str
    recordedBy: str
    recordedByName: str
    status: str
    notes: str | None


@router.post(
    "/",
    response_model=ExpenseResponse,
    summary="Create expense",
    description="Create a new expense for a project. Requires access to the project.",
    openapi_extra={
        "x-user-stories": "Story 3.1 - Controlled Expense Authorization, Story 3.2 - Real-Time Budget Utilization Monitoring"
    },
)
def create_expense(
    data: CreateExpenseRequest,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ExpenseResponse:
    role = current_user["role"]
    user_id = current_user["user_id"]

    project_row = db.execute(
        text("SELECT id FROM projects WHERE id = :pid"),
        {"pid": data.projectId},
    ).fetchone()

    if not project_row:
        raise HTTPException(status_code=404, detail="Project not found")

    if role not in ("agency_owner", "ops_admin"):
        has_access = False

        if role == "project_manager":
            has_access = (
                db.execute(
                    text(
                        "SELECT 1 FROM projects WHERE id = :pid AND project_manager_id = :uid"
                    ),
                    {"pid": data.projectId, "uid": user_id},
                ).fetchone()
                is not None
            )

        elif role == "team_member":
            has_access = (
                db.execute(
                    text(
                        "SELECT 1 FROM project_team_members WHERE project_id = :pid AND user_id = :uid"
                    ),
                    {"pid": data.projectId, "uid": user_id},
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
                    {"pid": data.projectId, "uid": user_id},
                ).fetchone()
                is not None
            )

        if not has_access:
            raise HTTPException(
                status_code=403, detail="You don't have access to this project"
            )

    valid_categories = [
        "design",
        "development",
        "production",
        "strategy",
        "materials",
        "software",
        "travel",
        "other",
    ]
    if data.category not in valid_categories:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid category. Must be one of: {', '.join(valid_categories)}",
        )

    expense_id = f"exp_{uuid.uuid4().hex[:8]}"

    db.execute(
        text("""
            INSERT INTO expenses (id, project_id, title, category, amount, date, recorded_by, status, notes)
            VALUES (:id, :project_id, :title, :category, :amount, :date, :recorded_by, 'submitted', :notes)
        """),
        {
            "id": expense_id,
            "project_id": data.projectId,
            "title": data.title,
            "category": data.category,
            "amount": data.amount,
            "date": data.date,
            "recorded_by": user_id,
            "notes": data.notes,
        },
    )
    db.commit()

    user_row = db.execute(
        text("SELECT name FROM users WHERE id = :uid"),
        {"uid": user_id},
    ).fetchone()

    return ExpenseResponse(
        id=expense_id,
        projectId=data.projectId,
        title=data.title,
        category=data.category,
        amount=data.amount,
        date=data.date,
        recordedBy=user_id,
        recordedByName=user_row[0] if user_row else "Unknown",
        status="submitted",
        notes=data.notes,
    )

"""
Create budget API endpoint.

POST /api/budgets — Create a new budget request with line items.
"""

import uuid
from datetime import datetime, timezone
from typing import Annotated, List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.db.dependencies import get_db

router = APIRouter()


class LineItemInput(BaseModel):
    description: str
    category: str
    quantity: float = 1
    unitCost: float


class CreateBudgetRequest(BaseModel):
    projectId: str
    title: str
    description: str
    lineItems: List[LineItemInput]
    notes: Optional[str] = None


class BudgetLineItemResponse(BaseModel):
    id: str
    description: str
    category: str
    quantity: float
    unitCost: float
    total: float


class CreateBudgetResponse(BaseModel):
    id: str
    projectId: str
    projectName: str
    title: str
    description: str
    requestedBy: str
    requestedByName: str
    status: str
    lineItems: List[BudgetLineItemResponse]
    totalAmount: float
    submittedAt: str
    notes: Optional[str] = None


@router.post(
    "/",
    response_model=CreateBudgetResponse,
    summary="Create budget",
    description="Create a new budget request. Requires agency_owner, ops_admin, or project_manager role.",
    openapi_extra={"x-user-stories": "Story 3.1 - Controlled Expense Authorization"},
)
def create_budget(
    data: CreateBudgetRequest,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> CreateBudgetResponse:
    role = current_user["role"]
    user_id = current_user["user_id"]

    if role not in ("agency_owner", "ops_admin", "project_manager"):
        raise HTTPException(
            status_code=403,
            detail="Only agency owners, ops admins, and project managers can create budget requests",
        )

    project_row = db.execute(
        text("SELECT id, name FROM projects WHERE id = :pid"),
        {"pid": data.projectId},
    ).fetchone()

    if not project_row:
        raise HTTPException(status_code=404, detail="Project not found")

    if role == "project_manager":
        pm_check = db.execute(
            text(
                "SELECT 1 FROM projects WHERE id = :pid AND project_manager_id = :uid"
            ),
            {"pid": data.projectId, "uid": user_id},
        ).fetchone()
        if not pm_check:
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
        "other",
    ]
    for li in data.lineItems:
        if li.category not in valid_categories:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid category '{li.category}'. Must be one of: {', '.join(valid_categories)}",
            )

    budget_id = f"bud_{uuid.uuid4().hex[:8]}"
    submitted_at = datetime.now(timezone.utc)

    total_amount = sum(li.quantity * li.unitCost for li in data.lineItems)

    db.execute(
        text("""
            INSERT INTO budget_requests (
                id, project_id, title, description, requested_by, status,
                total_amount, submitted_at, notes
            ) VALUES (
                :id, :project_id, :title, :description, :requested_by, 'pending',
                :total_amount, :submitted_at, :notes
            )
        """),
        {
            "id": budget_id,
            "project_id": data.projectId,
            "title": data.title,
            "description": data.description,
            "requested_by": user_id,
            "total_amount": total_amount,
            "submitted_at": submitted_at,
            "notes": data.notes,
        },
    )

    line_item_responses = []
    for li in data.lineItems:
        li_id = f"bli_{uuid.uuid4().hex[:8]}"
        li_total = li.quantity * li.unitCost
        db.execute(
            text("""
                INSERT INTO budget_line_items (
                    id, budget_id, description, category, quantity, unit_cost, total
                ) VALUES (:id, :budget_id, :description, :category, :quantity, :unit_cost, :total)
            """),
            {
                "id": li_id,
                "budget_id": budget_id,
                "description": li.description,
                "category": li.category,
                "quantity": li.quantity,
                "unit_cost": li.unitCost,
                "total": li_total,
            },
        )
        line_item_responses.append(
            BudgetLineItemResponse(
                id=li_id,
                description=li.description,
                category=li.category,
                quantity=li.quantity,
                unitCost=li.unitCost,
                total=li_total,
            )
        )

    db.commit()

    user_row = db.execute(
        text("SELECT name FROM users WHERE id = :uid"),
        {"uid": user_id},
    ).fetchone()

    return CreateBudgetResponse(
        id=budget_id,
        projectId=data.projectId,
        projectName=project_row[1],
        title=data.title,
        description=data.description,
        requestedBy=user_id,
        requestedByName=user_row[0] if user_row else "Unknown",
        status="pending",
        lineItems=line_item_responses,
        totalAmount=total_amount,
        submittedAt=submitted_at.isoformat(),
        notes=data.notes,
    )

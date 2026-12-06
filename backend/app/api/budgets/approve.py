"""
Budget approval API endpoint.

POST /api/budgets/{budget_id}/approve — Approve a budget request.
"""

from datetime import datetime, timezone
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.db.dependencies import get_db

router = APIRouter()


class ApproveRequest(BaseModel):
    notes: Optional[str] = None


class ApproveResponse(BaseModel):
    success: bool
    message: str
    newStatus: str


@router.post(
    "/{budget_id}/approve",
    response_model=ApproveResponse,
    summary="Approve budget",
    description="Approve a budget request. Agency roles approve agency side, clients approve client side.",
    openapi_extra={
        "x-user-stories": "Story 3.1 - Controlled Expense Authorization, Story 3.3 - Client Data Isolation"
    },
)
def approve_budget(
    budget_id: str,
    data: ApproveRequest,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ApproveResponse:
    role = current_user["role"]
    user_id = current_user["user_id"]

    budget = db.execute(
        text("SELECT id, project_id, status FROM budget_requests WHERE id = :bid"),
        {"bid": budget_id},
    ).fetchone()

    if not budget:
        raise HTTPException(status_code=404, detail="Budget not found")

    project_id = budget[1]
    current_status = budget[2]

    if current_status == "rejected":
        raise HTTPException(status_code=400, detail="Cannot approve a rejected budget")
    if current_status == "draft":
        raise HTTPException(status_code=400, detail="Cannot approve a draft budget")

    if role in ("agency_owner", "ops_admin"):
        pass
    elif role == "client":
        client_check = db.execute(
            text("""
                SELECT 1 FROM projects p
                WHERE p.id = :pid
                AND p.client_id IN (SELECT id FROM clients WHERE user_id = :uid)
            """),
            {"pid": project_id, "uid": user_id},
        ).fetchone()
        if not client_check:
            raise HTTPException(status_code=403, detail="Access denied")
    else:
        raise HTTPException(
            status_code=403, detail="Only clients or agency admins can approve budgets"
        )

    now = datetime.now(timezone.utc)

    if role == "client":
        db.execute(
            text("""
                UPDATE budget_requests
                SET client_approved_by = :uid,
                    client_approved_at = :now,
                    client_approval_notes = :notes
                WHERE id = :bid
            """),
            {"uid": user_id, "now": now, "notes": data.notes, "bid": budget_id},
        )
    else:
        db.execute(
            text("""
                UPDATE budget_requests
                SET agency_approved_by = :uid,
                    agency_approved_at = :now
                WHERE id = :bid
            """),
            {"uid": user_id, "now": now, "bid": budget_id},
        )

    db.commit()

    updated = db.execute(
        text("""
            SELECT agency_approved_by, client_approved_by
            FROM budget_requests WHERE id = :bid
        """),
        {"bid": budget_id},
    ).fetchone()

    if updated is None:
        raise HTTPException(status_code=404, detail="Budget not found after update")

    has_agency = updated[0] is not None
    has_client = updated[1] is not None

    if has_agency and has_client:
        new_status = "approved"
    elif has_agency and not has_client:
        new_status = "agency_approved"
    elif not has_agency and has_client:
        new_status = "client_approved"
    else:
        new_status = "pending"

    return ApproveResponse(
        success=True,
        message="Budget approved successfully",
        newStatus=new_status,
    )

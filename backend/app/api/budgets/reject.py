"""
Budget rejection API endpoint.

POST /api/budgets/{budget_id}/reject — Reject a budget request.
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


class RejectRequest(BaseModel):
    reason: str


class RejectResponse(BaseModel):
    success: bool
    message: str


@router.post(
    "/{budget_id}/reject",
    response_model=RejectResponse,
    summary="Reject budget",
    description="Reject a budget request. Either party can reject.",
    openapi_extra={
        "x-user-stories": "Story 3.1 - Controlled Expense Authorization, Story 3.3 - Client Data Isolation"
    },
)
def reject_budget(
    budget_id: str,
    data: RejectRequest,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> RejectResponse:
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
        raise HTTPException(status_code=400, detail="Budget is already rejected")
    if current_status == "draft":
        raise HTTPException(status_code=400, detail="Cannot reject a draft budget")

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
            status_code=403, detail="Only clients or agency admins can reject budgets"
        )

    now = datetime.now(timezone.utc)

    if role == "client":
        db.execute(
            text("""
                UPDATE budget_requests
                SET status = 'rejected',
                    client_approval_notes = :reason,
                    client_approved_by = NULL,
                    client_approved_at = NULL
                WHERE id = :bid
            """),
            {"reason": data.reason, "bid": budget_id},
        )
    else:
        db.execute(
            text("""
                UPDATE budget_requests
                SET status = 'rejected',
                    agency_rejection_notes = :reason,
                    agency_approved_by = NULL,
                    agency_approved_at = NULL
                WHERE id = :bid
            """),
            {"reason": data.reason, "bid": budget_id},
        )

    db.commit()

    return RejectResponse(
        success=True,
        message="Budget rejected",
    )

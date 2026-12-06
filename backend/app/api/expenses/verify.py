"""
Verify expense API endpoint.

POST /api/expenses/{expense_id}/verify — Verify an expense.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.db.dependencies import get_db

router = APIRouter()


class VerifyResponse(BaseModel):
    success: bool
    message: str
    expenseId: str
    newStatus: str


@router.post(
    "/{expense_id}/verify",
    response_model=VerifyResponse,
    summary="Verify expense",
    description="Verify an expense. Only agency admins and project managers can verify.",
    openapi_extra={
        "x-user-stories": "Story 3.1 - Controlled Expense Authorization, Story 3.2 - Real-Time Budget Utilization Monitoring"
    },
)
def verify_expense(
    expense_id: str,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> VerifyResponse:
    role = current_user["role"]
    user_id = current_user["user_id"]

    expense_row = db.execute(
        text("SELECT id, project_id, status FROM expenses WHERE id = :eid"),
        {"eid": expense_id},
    ).fetchone()

    if not expense_row:
        raise HTTPException(status_code=404, detail="Expense not found")

    project_id = expense_row[1]
    current_status = expense_row[2]

    if current_status == "verified":
        raise HTTPException(status_code=400, detail="Expense is already verified")

    if current_status == "disputed":
        raise HTTPException(status_code=400, detail="Cannot verify a disputed expense")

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

        if not has_access:
            raise HTTPException(
                status_code=403,
                detail="Only agency admins or project managers can verify expenses",
            )

    db.execute(
        text("""
            UPDATE expenses
            SET status = 'verified'
            WHERE id = :eid
        """),
        {"eid": expense_id},
    )
    db.commit()

    return VerifyResponse(
        success=True,
        message="Expense verified successfully",
        expenseId=expense_id,
        newStatus="verified",
    )

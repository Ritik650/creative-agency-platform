"""
Budget detail API endpoint.

GET /api/budgets/{budget_id} — Get a single budget request with line items.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.db.dependencies import get_db

router = APIRouter()


class BudgetLineItem(BaseModel):
    id: str
    description: str
    category: str
    quantity: float
    unitCost: float
    total: float


class BudgetDetailResponse(BaseModel):
    id: str
    projectId: str
    projectName: str
    title: str
    description: str
    requestedBy: str
    requestedByName: str
    status: str
    lineItems: list[BudgetLineItem]
    totalAmount: float
    submittedAt: str
    agencyApprovedBy: str | None
    agencyApprovedByName: str | None
    agencyApprovedAt: str | None
    clientApprovedBy: str | None
    clientApprovedByName: str | None
    clientApprovedAt: str | None
    notes: str | None


def compute_budget_status(
    status: str,
    agency_approved_by: str | None,
    client_approved_by: str | None,
) -> str:
    if status in ("draft", "revised", "rejected"):
        return status
    has_agency = agency_approved_by is not None
    has_client = client_approved_by is not None
    if has_agency and has_client:
        return "approved"
    if not has_agency and not has_client:
        return "pending"
    if has_agency and not has_client:
        return "agency_approved"
    return "client_approved"


@router.get(
    "/{budget_id}",
    response_model=BudgetDetailResponse,
    summary="Get budget detail",
    description="Get a single budget request with its line items.",
    openapi_extra={
        "x-user-stories": "Story 3.1 - Controlled Expense Authorization, Story 3.2 - Real-Time Budget Utilization Monitoring"
    },
)
def get_budget_detail(
    budget_id: str,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> BudgetDetailResponse:
    role = current_user["role"]
    user_id = current_user["user_id"]

    row = db.execute(
        text("""
            SELECT
                b.id, b.project_id, COALESCE(p.name, 'Unknown') AS project_name,
                b.title, b.description,
                b.requested_by, COALESCE(req_u.name, 'Unknown') AS requested_by_name,
                b.status, b.total_amount, b.submitted_at,
                b.agency_approved_by, COALESCE(agency_u.name, NULL) AS agency_approved_by_name,
                b.agency_approved_at,
                b.client_approved_by, COALESCE(client_u.name, NULL) AS client_approved_by_name,
                b.client_approved_at,
                b.notes
            FROM budget_requests b
            LEFT JOIN projects p ON b.project_id = p.id
            LEFT JOIN users req_u ON b.requested_by = req_u.id
            LEFT JOIN users agency_u ON b.agency_approved_by = agency_u.id
            LEFT JOIN users client_u ON b.client_approved_by = client_u.id
            WHERE b.id = :budget_id
        """),
        {"budget_id": budget_id},
    ).fetchone()

    if not row:
        raise HTTPException(status_code=404, detail="Budget not found")

    project_id = row[1]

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
                status_code=403, detail="You don't have access to this budget"
            )

    li_rows = db.execute(
        text("""
            SELECT id, description, category, quantity, unit_cost, total
            FROM budget_line_items
            WHERE budget_id = :budget_id
            ORDER BY id ASC
        """),
        {"budget_id": budget_id},
    ).fetchall()

    line_items = [
        BudgetLineItem(
            id=li[0],
            description=li[1],
            category=li[2],
            quantity=float(li[3]),
            unitCost=float(li[4]),
            total=float(li[5]),
        )
        for li in li_rows
    ]

    computed_status = compute_budget_status(row[7], row[10], row[13])

    return BudgetDetailResponse(
        id=row[0],
        projectId=row[1],
        projectName=row[2],
        title=row[3],
        description=row[4],
        requestedBy=row[5],
        requestedByName=row[6],
        status=computed_status,
        lineItems=line_items,
        totalAmount=float(row[8]),
        submittedAt=row[9].isoformat() if row[9] else "",
        agencyApprovedBy=row[10],
        agencyApprovedByName=row[11],
        agencyApprovedAt=row[12].isoformat() if row[12] else None,
        clientApprovedBy=row[13],
        clientApprovedByName=row[14],
        clientApprovedAt=row[15].isoformat() if row[15] else None,
        notes=row[16],
    )

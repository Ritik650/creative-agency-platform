"""
List budgets API endpoint.

GET /api/budgets — Get all budget requests accessible to the current user.
"""

from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.db.dependencies import get_db

router = APIRouter()


class BudgetListItem(BaseModel):
    id: str
    projectId: str
    projectName: str
    title: str
    description: str
    requestedBy: str
    requestedByName: str
    status: str
    totalAmount: float
    submittedAt: str
    agencyApprovedBy: str | None
    agencyApprovedByName: str | None
    agencyApprovedAt: str | None
    clientApprovedBy: str | None
    clientApprovedByName: str | None
    clientApprovedAt: str | None


class BudgetListResponse(BaseModel):
    budgets: list[BudgetListItem]
    total: int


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
    "/",
    response_model=BudgetListResponse,
    summary="List budgets",
    description="Get all budget requests accessible to the current user.",
    openapi_extra={
        "x-user-stories": "Story 3.1 - Controlled Expense Authorization, Story 3.2 - Real-Time Budget Utilization Monitoring, Story 3.3 - Client Data Isolation"
    },
)
def list_budgets(
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    status: Optional[str] = Query(None, description="Filter by computed status"),
    project_id: Optional[str] = Query(None, description="Filter by project ID"),
) -> BudgetListResponse:
    role = current_user["role"]
    user_id = current_user["user_id"]

    filters = []
    params: dict = {}

    if role == "team_member":
        return BudgetListResponse(budgets=[], total=0)

    if role == "agency_owner" or role == "ops_admin":
        pass
    elif role == "project_manager":
        filters.append(
            "b.project_id IN (SELECT id FROM projects WHERE project_manager_id = :user_id)"
        )
        params["user_id"] = user_id
    elif role == "client":
        filters.append(
            """
            b.project_id IN (
                SELECT p.id FROM projects p
                WHERE p.client_id IN (SELECT id FROM clients WHERE user_id = :user_id)
            )
            """
        )
        params["user_id"] = user_id
        filters.append("b.status NOT IN ('draft', 'revised')")
    else:
        raise HTTPException(status_code=403, detail="Access denied")

    if project_id:
        filters.append("b.project_id = :project_id")
        params["project_id"] = project_id

    where_clause = " AND ".join(filters) if filters else "1=1"

    rows = db.execute(
        text(f"""
            SELECT
                b.id, b.project_id, COALESCE(p.name, 'Unknown') AS project_name,
                b.title, b.description,
                b.requested_by, COALESCE(req_u.name, 'Unknown') AS requested_by_name,
                b.status, b.total_amount, b.submitted_at,
                b.agency_approved_by, COALESCE(agency_u.name, NULL) AS agency_approved_by_name,
                b.agency_approved_at,
                b.client_approved_by, COALESCE(client_u.name, NULL) AS client_approved_by_name,
                b.client_approved_at
            FROM budget_requests b
            LEFT JOIN projects p ON b.project_id = p.id
            LEFT JOIN users req_u ON b.requested_by = req_u.id
            LEFT JOIN users agency_u ON b.agency_approved_by = agency_u.id
            LEFT JOIN users client_u ON b.client_approved_by = client_u.id
            WHERE {where_clause}
            ORDER BY b.submitted_at DESC, b.id ASC
        """),
        params,
    ).fetchall()

    budgets = []
    for r in rows:
        computed_status = compute_budget_status(r[7], r[10], r[13])
        if status and computed_status != status:
            continue
        budgets.append(
            BudgetListItem(
                id=r[0],
                projectId=r[1],
                projectName=r[2],
                title=r[3],
                description=r[4],
                requestedBy=r[5],
                requestedByName=r[6],
                status=computed_status,
                totalAmount=float(r[8]),
                submittedAt=r[9].isoformat() if r[9] else "",
                agencyApprovedBy=r[10],
                agencyApprovedByName=r[11],
                agencyApprovedAt=r[12].isoformat() if r[12] else None,
                clientApprovedBy=r[13],
                clientApprovedByName=r[14],
                clientApprovedAt=r[15].isoformat() if r[15] else None,
            )
        )

    return BudgetListResponse(budgets=budgets, total=len(budgets))

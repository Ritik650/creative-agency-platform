"""
Project Budgets API endpoint.

GET /api/projects/{projectId}/budgets — Get all budget requests for a project
with their line items.
"""

from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.db.dependencies import get_db

router = APIRouter()


# =========================
# Schemas
# =========================


class BudgetLineItem(BaseModel):
    """A single line item within a budget request."""

    id: str
    description: str
    category: str
    quantity: float
    unitCost: float
    total: float


class BudgetRequestItem(BaseModel):
    """A single budget request for a project."""

    id: str
    projectId: str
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


class ProjectBudgetsResponse(BaseModel):
    budgets: list[BudgetRequestItem]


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


# =========================
# Endpoint
# =========================


@router.get(
    "/{project_id}/budgets",
    response_model=ProjectBudgetsResponse,
    summary="Get project budgets",
    description="Get all budget requests for a project with their line items.",
    openapi_extra={
        "x-user-stories": "Story 3.1 - Controlled Expense Authorization, Story 3.2 - Real-Time Budget Utilization Monitoring, Story 3.3 - Client Data Isolation"
    },
)
def get_project_budgets(
    project_id: str,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    status: Optional[str] = Query(None, description="Filter by status"),
) -> ProjectBudgetsResponse:
    """
    Get budget requests for a project.

    Access control mirrors the project detail endpoint:
    - agency_owner, ops_admin: any project
    - project_manager: only their managed projects
    - team_member: only projects they belong to
    - client: only their client's projects
    """
    role = current_user["role"]
    user_id = current_user["user_id"]

    # =========================
    # Project Exists
    # =========================
    project_row = db.execute(
        text("SELECT id FROM projects WHERE id = :pid"),
        {"pid": project_id},
    ).fetchone()

    if not project_row:
        raise HTTPException(status_code=404, detail="Project not found")

    # =========================
    # RBAC
    # =========================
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
                status_code=403, detail="You don't have access to this project"
            )

    # =========================
    # Build Filters
    # =========================
    filters = ["b.project_id = :project_id"]
    params: dict = {"project_id": project_id}

    if status:
        filters.append("b.status = :status")
        params["status"] = status

    where_clause = " AND ".join(filters)

    # =========================
    # Fetch Budget Requests
    # =========================
    rows = db.execute(
        text(f"""
            SELECT
                b.id, b.project_id, b.title, b.description,
                b.requested_by,
                COALESCE(req_u.name, 'Unknown') AS requested_by_name,
                b.status, b.total_amount, b.submitted_at,
                b.agency_approved_by,
                COALESCE(agency_u.name, NULL) AS agency_approved_by_name,
                b.agency_approved_at,
                b.client_approved_by,
                COALESCE(client_u.name, NULL) AS client_approved_by_name,
                b.client_approved_at,
                b.notes
            FROM budget_requests b
            LEFT JOIN users req_u ON b.requested_by = req_u.id
            LEFT JOIN users agency_u ON b.agency_approved_by = agency_u.id
            LEFT JOIN users client_u ON b.client_approved_by = client_u.id
            WHERE {where_clause}
            ORDER BY b.submitted_at DESC, b.id ASC
        """),
        params,
    ).fetchall()

    # =========================
    # Fetch Line Items for all budgets
    # =========================
    budget_ids = [r[0] for r in rows]
    line_items_map: dict[str, list[BudgetLineItem]] = {}

    if budget_ids:
        placeholders = ", ".join(f":bid_{i}" for i in range(len(budget_ids)))
        li_params = {f"bid_{i}": bid for i, bid in enumerate(budget_ids)}
        li_rows = db.execute(
            text(f"""
                SELECT id, budget_id, description, category, quantity, unit_cost, total
                FROM budget_line_items
                WHERE budget_id IN ({placeholders})
                ORDER BY id ASC
            """),
            li_params,
        ).fetchall()

        for li in li_rows:
            budget_id = li[1]
            if budget_id not in line_items_map:
                line_items_map[budget_id] = []
            line_items_map[budget_id].append(
                BudgetLineItem(
                    id=li[0],
                    description=li[2],
                    category=li[3],
                    quantity=float(li[4]),
                    unitCost=float(li[5]),
                    total=float(li[6]),
                )
            )

    # =========================
    # Assemble Response
    # =========================
    budgets = []
    for r in rows:
        computed_status = compute_budget_status(r[6], r[9], r[12])
        if status and computed_status != status:
            continue
        budgets.append(
            BudgetRequestItem(
                id=r[0],
                projectId=r[1],
                title=r[2],
                description=r[3],
                requestedBy=r[4],
                requestedByName=r[5],
                status=computed_status,
                lineItems=line_items_map.get(r[0], []),
                totalAmount=float(r[7]),
                submittedAt=r[8].isoformat() if r[8] else "",
                agencyApprovedBy=r[9],
                agencyApprovedByName=r[10],
                agencyApprovedAt=r[11].isoformat() if r[11] else None,
                clientApprovedBy=r[12],
                clientApprovedByName=r[13],
                clientApprovedAt=r[14].isoformat() if r[14] else None,
                notes=r[15],
            )
        )

    return ProjectBudgetsResponse(budgets=budgets)

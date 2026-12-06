"""
Project Expenses API endpoint.

GET /api/projects/{projectId}/expenses — Get all expenses for a project with
optional filtering by status and category.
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


class ProjectExpenseItem(BaseModel):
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


class ProjectExpenseStats(BaseModel):
    totalVerified: float
    totalSubmitted: float
    totalDisputed: float
    totalAll: float
    count: int


class ProjectExpensesResponse(BaseModel):
    expenses: list[ProjectExpenseItem]
    stats: ProjectExpenseStats


# =========================
# Endpoint
# =========================


@router.get(
    "/{project_id}/expenses",
    response_model=ProjectExpensesResponse,
    summary="Get project expenses",
    description="Get all expenses for a project with optional filtering by status and category.",
    openapi_extra={"x-user-stories": "Story 3.1 - Controlled Expense Authorization, Story 3.2 - Real-Time Budget Utilization Monitoring, Story 3.3 - Client Data Isolation"},
)
def get_project_expenses(
    project_id: str,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    status: Optional[str] = Query(None, description="Filter by status"),
    category: Optional[str] = Query(None, description="Filter by category"),
) -> ProjectExpensesResponse:
    """
    Get expenses for a project.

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
    filters = ["e.project_id = :project_id"]
    params: dict = {"project_id": project_id}

    if status:
        filters.append("e.status = :status")
        params["status"] = status

    if category:
        filters.append("e.category = :category")
        params["category"] = category

    where_clause = " AND ".join(filters)

    # =========================
    # Fetch Expenses
    # =========================
    rows = db.execute(
        text(f"""
            SELECT
                e.id, e.project_id, e.title, e.category,
                e.amount, e.date, e.recorded_by,
                COALESCE(u.name, 'Unknown') AS recorded_by_name,
                e.status, e.notes
            FROM expenses e
            LEFT JOIN users u ON e.recorded_by = u.id
            WHERE {where_clause}
            ORDER BY e.date DESC, e.id ASC
        """),
        params,
    ).fetchall()

    expenses = [
        ProjectExpenseItem(
            id=r[0],
            projectId=r[1],
            title=r[2],
            category=r[3],
            amount=float(r[4]),
            date=r[5].isoformat() if r[5] else "",
            recordedBy=r[6],
            recordedByName=r[7],
            status=r[8],
            notes=r[9],
        )
        for r in rows
    ]

    # =========================
    # Stats (always over full project, ignoring filters)
    # =========================
    stats_row = db.execute(
        text("""
            SELECT
                COALESCE(SUM(CASE WHEN status = 'verified'  THEN amount ELSE 0 END), 0),
                COALESCE(SUM(CASE WHEN status = 'submitted' THEN amount ELSE 0 END), 0),
                COALESCE(SUM(CASE WHEN status = 'disputed'  THEN amount ELSE 0 END), 0),
                COALESCE(SUM(amount), 0),
                COUNT(*)
            FROM expenses
            WHERE project_id = :project_id
        """),
        {"project_id": project_id},
    ).fetchone()

    stats = ProjectExpenseStats(
        totalVerified=float(stats_row[0]),
        totalSubmitted=float(stats_row[1]),
        totalDisputed=float(stats_row[2]),
        totalAll=float(stats_row[3]),
        count=stats_row[4],
    )

    return ProjectExpensesResponse(expenses=expenses, stats=stats)

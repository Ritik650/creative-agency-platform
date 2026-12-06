"""
Project Creation API endpoints.
"""

from typing import Annotated, List, Optional
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr, Field

from app.auth.dependencies import get_current_user
from app.db.dependencies import get_db

router = APIRouter(tags=["projects"])

# =========================
# Schemas
# =========================


class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=1000)
    clientId: str = Field(..., description="Client ID")
    projectManagerId: str = Field(..., description="Project Manager ID")
    teamMemberIds: List[str] = Field(default_factory=list)
    status: str = Field("planning", description="Project status")
    priority: str = Field("medium", description="Project priority")
    startDate: str = Field(..., description="Start date in YYYY-MM-DD format")
    endDate: str = Field(..., description="End date in YYYY-MM-DD format")
    totalBudget: float = Field(..., gt=0, description="Total budget amount")
    currency: str = Field("INR", description="Currency code")
    tags: List[str] = Field(default_factory=list)


class ProjectResponse(BaseModel):
    id: str
    name: str
    description: Optional[str]
    clientId: str
    clientName: Optional[str]
    projectManagerId: str
    projectManagerName: Optional[str]
    teamMemberIds: List[str]
    status: str
    priority: str
    startDate: str
    endDate: str
    totalBudget: float
    currency: str
    tags: List[str]
    createdAt: str
    updatedAt: str


# =========================
# Create Project Endpoint
# =========================


@router.post(
    "/create",
    response_model=ProjectResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create new project",
    description="Create a new project. Only agency_owner, ops_admin, and project_manager can create projects.",
    openapi_extra={"x-user-stories": "Story 1.1 - Structured Project Creation"},
)
def create_project(
    payload: ProjectCreate,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ProjectResponse:
    """
    Create a new project.

    Errors:
    401: Not authenticated
    403: Insufficient permissions
    400: Invalid input / invalid dates
    404: Client or project manager not found
    409: Duplicate project name
    """
    # =========================
    # RBAC Check
    # =========================
    if current_user["role"] not in ["agency_owner", "ops_admin", "project_manager"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only agency owners, ops admins, and project managers can create projects",
        )

    # =========================
    # Validate Dates
    # =========================
    try:
        start_date = date.fromisoformat(payload.startDate)
        end_date = date.fromisoformat(payload.endDate)
        if end_date < start_date:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="End date must be after start date",
            )
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid date format. Use YYYY-MM-DD",
        )

    # =========================
    # Check Client Exists
    # =========================
    client_check = db.execute(
        text("SELECT 1 FROM clients WHERE id = :id"), {"id": payload.clientId}
    ).fetchone()

    if not client_check:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Client not found"
        )

    # =========================
    # Check Project Manager Exists
    # =========================
    pm_check = db.execute(
        text("SELECT 1 FROM users WHERE id = :id AND role = 'project_manager'"),
        {"id": payload.projectManagerId},
    ).fetchone()

    if not pm_check:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project manager not found or invalid role",
        )

    # =========================
    # Check Team Members Exist
    # =========================
    if payload.teamMemberIds:
        placeholders = ", ".join(f":id{i}" for i in range(len(payload.teamMemberIds)))
        team_check = db.execute(
            text(
                f"SELECT id FROM users WHERE id IN ({placeholders}) AND role = 'team_member'"
            ),
            {f"id{i}": uid for i, uid in enumerate(payload.teamMemberIds)},
        ).fetchall()

        found_ids = {r[0] for r in team_check}
        missing_ids = set(payload.teamMemberIds) - found_ids
        if missing_ids:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Team members not found: {', '.join(missing_ids)}",
            )

    # =========================
    # Duplicate Check
    # =========================
    duplicate_check = db.execute(
        text("SELECT 1 FROM projects WHERE name = :name"), {"name": payload.name}
    ).fetchone()

    if duplicate_check:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A project with this name already exists",
        )

    # =========================
    # Generate Project ID
    # =========================
    last_id = db.execute(
        text("""
        SELECT id FROM projects 
        ORDER BY id DESC 
        LIMIT 1
    """)
    ).fetchone()

    if last_id:
        last_num = int(last_id[0].split("_")[1])
        new_id = f"prj_{str(last_num + 1).zfill(3)}"
    else:
        new_id = "prj_001"

    # =========================
    # Insert Project
    # =========================
    insert_query = text("""
        INSERT INTO projects (
            id, name, description, client_id, project_manager_id,
            status, priority, start_date, end_date, total_budget,
            currency, tags
        )
        VALUES (
            :id, :name, :description, :clientId, :projectManagerId,
            :status, :priority, :startDate, :endDate, :totalBudget,
            :currency, COALESCE(CAST(:tags AS text[]), ARRAY[]::text[])
        )
        RETURNING id, name, description, client_id, project_manager_id,
                  status, priority, start_date, end_date, total_budget,
                  currency, tags, created_at, updated_at
    """)

    try:
        result = db.execute(
            insert_query,
            {
                "id": new_id,
                "name": payload.name,
                "description": payload.description if payload.description is not None else "",
                "clientId": payload.clientId,
                "projectManagerId": payload.projectManagerId,
                "status": payload.status,
                "priority": payload.priority,
                "startDate": payload.startDate,
                "endDate": payload.endDate,
                "totalBudget": payload.totalBudget,
                "currency": payload.currency,
                "tags": payload.tags if payload.tags else None,
            },
        )

        row = result.fetchone()
        db.commit()

    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create project",
        )

    # =========================
    # Insert Team Members
    # =========================
    if payload.teamMemberIds:
        team_insert_query = text("""
            INSERT INTO project_team_members (project_id, user_id)
            VALUES (:projectId, :userId)
        """)

        for user_id in payload.teamMemberIds:
            db.execute(team_insert_query, {"projectId": new_id, "userId": user_id})

        db.commit()

    if row is None:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create project",
        )

    # =========================
    # Response Mapping
    # =========================
    return ProjectResponse(
        id=row[0],
        name=row[1],
        description=row[2],
        clientId=row[3],
        clientName=None,
        projectManagerId=row[4],
        projectManagerName=None,
        teamMemberIds=payload.teamMemberIds,
        status=row[5],
        priority=row[6],
        startDate=row[7].isoformat() if row[7] else "",
        endDate=row[8].isoformat() if row[8] else "",
        totalBudget=float(row[9]) if row[9] else 0.0,
        currency=row[10],
        tags=row[11] if row[11] else [],
        createdAt=row[12].isoformat() if row[12] else "",
        updatedAt=row[13].isoformat() if row[13] else "",
    )

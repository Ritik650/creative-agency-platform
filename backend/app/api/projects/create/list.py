"""
Project Listing API endpoints.
Provides endpoints to list clients, project managers, and team members for project creation.
"""
from typing import Annotated, List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.auth.dependencies import get_current_user
from app.db.dependencies import get_db

router = APIRouter(tags=["projects"])

# =========================
# Schemas
# =========================

class ClientItem(BaseModel):
    id: str
    name: str
    industry: str
    contactName: str
    contactEmail: str
    contactPhone: str
    status: str
    since: str
    userId: Optional[str] = None

class ProjectManagerItem(BaseModel):
    id: str
    email: str
    name: str
    role: str
    jobTitle: Optional[str] = None
    weeklyCapacity: Optional[int] = None

class TeamMemberItem(BaseModel):
    id: str
    email: str
    name: str
    role: str
    jobTitle: Optional[str] = None
    weeklyCapacity: Optional[int] = None

class ListClientsResult(BaseModel):
    success: bool
    error: Optional[str] = None
    clients: Optional[List[ClientItem]] = None
    total: Optional[int] = None

class ListProjectManagersResult(BaseModel):
    success: bool
    error: Optional[str] = None
    projectManagers: Optional[List[ProjectManagerItem]] = None
    total: Optional[int] = None

class ListTeamMembersResult(BaseModel):
    success: bool
    error: Optional[str] = None
    teamMembers: Optional[List[TeamMemberItem]] = None
    total: Optional[int] = None

# =========================
# List Clients Endpoint
# =========================

@router.get(
    "/clients",
    response_model=ListClientsResult,
    summary="List clients for project creation",
    description="List all clients accessible to the current user for project creation.",
    openapi_extra={"x-user-stories": "Story 1.1 - Structured Project Creation"},
)
def list_clients(
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ListClientsResult:
    """
    List all clients accessible to the current user.

    Errors:
    401: Not authenticated
    403: Insufficient permissions
    """
    role = current_user["role"]
    user_id = current_user["user_id"]

    # =========================
    # RBAC
    # =========================
    if role not in ["agency_owner", "ops_admin", "project_manager", "team_member"]:
        raise HTTPException(403, "Insufficient permissions")

    # =========================
    # Base Query
    # =========================
    query = """
        SELECT id, name, industry, contact_name, contact_email,
               contact_phone, status, since, user_id
        FROM clients
        WHERE 1=1
    """

    params = {}

    # =========================
    # Role Filtering
    # =========================
    if role == "team_member":
        query += """
            AND id IN (
                SELECT DISTINCT p.client_id
                FROM projects p
                JOIN project_team_members ptm ON p.id = ptm.project_id
                WHERE ptm.user_id = :uid
            )
        """
        params["uid"] = user_id

    elif role == "client":
        query += " AND user_id = :uid"
        params["uid"] = user_id

    query += " ORDER BY name"

    result = db.execute(text(query), params).fetchall()

    clients = [
        {
            "id": r[0],
            "name": r[1],
            "industry": r[2],
            "contactName": r[3],
            "contactEmail": r[4],
            "contactPhone": r[5],
            "status": r[6],
            "since": r[7].isoformat() if r[7] else None,
            "userId": r[8],
        }
        for r in result
    ]

    return {
        "success": True,
        "clients": clients,
        "total": len(clients)
    }

# =========================
# List Project Managers Endpoint
# =========================

@router.get(
    "/project-managers",
    response_model=ListProjectManagersResult,
    summary="List project managers for project creation",
    description="List all project managers accessible to the current user for project creation.",
    openapi_extra={"x-user-stories": "Story 1.1 - Structured Project Creation"},
)
def list_project_managers(
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ListProjectManagersResult:
    """
    List all project managers accessible to the current user.

    Errors:
    401: Not authenticated
    403: Insufficient permissions
    """
    role = current_user["role"]
    user_id = current_user["user_id"]

    # =========================
    # RBAC
    # =========================
    if role not in ["agency_owner", "ops_admin", "project_manager"]:
        raise HTTPException(403, "Insufficient permissions")

    # =========================
    # Base Query
    # =========================
    query = """
        SELECT id, email, name, role, job_title, weekly_capacity
        FROM users
        WHERE role = 'project_manager'
    """

    params = {}

    # =========================
    # Role Filtering
    # =========================
    if role == "project_manager":
        # Project manager can only see themselves
        query += " AND id = :uid"
        params["uid"] = user_id

    query += " ORDER BY name"

    result = db.execute(text(query), params).fetchall()

    project_managers = [
        {
            "id": r[0],
            "email": r[1],
            "name": r[2],
            "role": r[3],
            "jobTitle": r[4],
            "weeklyCapacity": r[5],
        }
        for r in result
    ]

    return {
        "success": True,
        "projectManagers": project_managers,
        "total": len(project_managers)
    }

# =========================
# List Team Members Endpoint
# =========================

@router.get(
    "/team-members",
    response_model=ListTeamMembersResult,
    summary="List team members for project creation",
    description="List all team members accessible to the current user for project creation.",
    openapi_extra={"x-user-stories": "Story 1.1 - Structured Project Creation"},
)
def list_team_members(
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ListTeamMembersResult:
    """
    List all team members accessible to the current user.

    Errors:
    401: Not authenticated
    403: Insufficient permissions
    """
    role = current_user["role"]
    user_id = current_user["user_id"]

    # =========================
    # RBAC
    # =========================
    if role not in ["agency_owner", "ops_admin", "project_manager"]:
        raise HTTPException(403, "Insufficient permissions")

    # =========================
    # Base Query
    # =========================
    query = """
        SELECT id, email, name, role, job_title, weekly_capacity
        FROM users
        WHERE role = 'team_member'
    """

    params = {}

    # =========================
    # Role Filtering
    # =========================
    if role == "project_manager":
        # Project manager can only see team members on their projects
        query += """
            AND id IN (
                SELECT DISTINCT ptm.user_id
                FROM project_team_members ptm
                JOIN projects p ON ptm.project_id = p.id
                WHERE p.project_manager_id = :uid
            )
        """
        params["uid"] = user_id

    query += " ORDER BY name"

    result = db.execute(text(query), params).fetchall()

    team_members = [
        {
            "id": r[0],
            "email": r[1],
            "name": r[2],
            "role": r[3],
            "jobTitle": r[4],
            "weeklyCapacity": r[5],
        }
        for r in result
    ]

    return {
        "success": True,
        "teamMembers": team_members,
        "total": len(team_members)
    }

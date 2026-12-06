"""
Client API endpoints.
"""

from datetime import date
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.db.dependencies import get_db

router = APIRouter( tags=["clients"])


# =========================
# Schemas
# =========================

class ClientCreate(BaseModel):
    name: str
    industry: str
    contactName: str
    contactEmail: EmailStr
    contactPhone: str
    address: str
    userId: Optional[str] = None


class ClientResponse(BaseModel):
    id: str
    name: str
    industry: str
    contactName: str
    contactEmail: str
    contactPhone: str
    address: str
    status: str
    since: date
    userId: Optional[str]


# =========================
# Create Client Endpoint
# =========================

@router.post(
    "/",
    response_model=ClientResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create new client",
    description="Create a new client company. Only agency_owner and ops_admin allowed.",
    openapi_extra={"x-user-stories": "Story 1.1 - Structured Project Creation, Story 3.3 - Client Data Isolation"},
)
def create_client(
    payload: ClientCreate,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ClientResponse:
    """
    Create a new client.

    Errors:
    401: Not authenticated
    403: Insufficient permissions
    400: Invalid input / invalid 
    409: Duplicate client name
    """

    # =========================
    # RBAC Check
    # =========================
    if current_user["role"] not in ["agency_owner", "ops_admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only agency owners and ops admins can create clients"
        )

    # check user role is client
    if payload.userId:
        user_check = db.execute(
            text("SELECT role FROM users WHERE id = :id"),
            {"id": payload.userId}
        ).fetchone()

        if not user_check:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid userId"
            )

        print(user_check)

        if user_check[0] != "client":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"userId must belong to a user with role 'client' (Found role: {user_check[0]})"
            )

    # =========================
    # Duplicate Check
    # =========================


    duplicate_check = db.execute(
        text("SELECT 1 FROM clients WHERE name = :name"),
        {"name": payload.name}
    ).fetchone()

    if duplicate_check:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A client with this name already exists"
        )
    
    print("Passed all validations, proceeding to create client")

    

    # =========================
    # Generate Client ID
    # =========================
    

    last_id = db.execute(text("""
        SELECT id FROM clients 
        ORDER BY id DESC 
        LIMIT 1
    """)).fetchone()

    if last_id:
        last_num = int(last_id[0].split("_")[1])
        new_id = f"cli_{str(last_num + 1).zfill(3)}"
    else:
        new_id = "cli_001"

    print(f"Generated new client ID: {new_id}")
    # =========================
    # Insert Client
    # =========================
    insert_query = text("""
        INSERT INTO clients (
            id, name, industry, contact_name, contact_email,
            contact_phone, address, status, since, user_id
        )
        VALUES (
            :id, :name, :industry, :contactName, :contactEmail,
            :contactPhone, :address, 'active', :since, :userId
        )
        RETURNING id, name, industry, contact_name, contact_email,
                  contact_phone, address, status, since, user_id
    """)

    print("Executing insert query with payload:", )
    try:
        result = db.execute(insert_query, {
            "id": new_id,
            "name": payload.name,
            "industry": payload.industry,
            "contactName": payload.contactName,
            "contactEmail": payload.contactEmail,
            "contactPhone": payload.contactPhone,
            "address": payload.address,
            "since": date.today(),
            "userId": payload.userId
        })
        print("Insert query executed, result:", result)

        row = result.fetchone()
        print("Fetched new client row:", row)

        db.commit()

    except Exception as e:
        print("REAL ERROR:", e)
        raise


    # =========================
    # Response Mapping
    # =========================
    return ClientResponse(
        id=row[0],
        name=row[1],
        industry=row[2],
        contactName=row[3],
        contactEmail=row[4],
        contactPhone=row[5],
        address=row[6],
        status=row[7],
        since=row[8],
        userId=row[9],
    )





@router.get(
    "/",
    summary="List all clients",
    openapi_extra={"x-user-stories": "Story 1.2 - Project Retrieval and Filtering, Story 3.3 - Client Data Isolation"},
)
def list_clients(
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    status: Optional[str] = None,
    search: Optional[str] = None,
):
    # =========================
    # RBAC
    # =========================
    role = current_user["role"]
    user_id = current_user["user_id"]

    if role not in ["agency_owner", "ops_admin", "project_manager", "team_member", "client"]:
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

    if status:
        query += " AND status = :status"
        params["status"] = status

    if search:
        query += """
            AND (
                name ILIKE '%' || :search || '%'
                OR contact_name ILIKE '%' || :search || '%'
            )
        """
        params["search"] = search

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
            "since": r[7],
            "userId": r[8],
        }
        for r in result
    ]

    return {
        "clients": clients,
        "total": len(clients)
    }



@router.get(
    "/{id}",
    summary="Get client details",
    openapi_extra={"x-user-stories": "Story 1.2 - Project Retrieval and Filtering, Story 3.3 - Client Data Isolation"},
)
def get_client(
    id: str,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    role = current_user["role"]
    user_id = current_user["user_id"]

    # =========================
    # Fetch Client + Projects
    # =========================
    print(f"Fetching details for client ID: {id} by user ID: {user_id} with role: {role}")  
    if user_id is None:
        raise HTTPException(status_code=401, detail="Not authenticated")



    query = text("""
        SELECT c.id, c.name, c.industry, c.contact_name, c.contact_email,
               c.contact_phone, c.address, c.status, c.since, c.user_id,
               p.id, p.name, p.status
        FROM clients c
        LEFT JOIN projects p ON c.id = p.client_id
        WHERE c.id = :id
    """)

    rows = db.execute(query, {"id": id}).fetchall()

    if not rows:
        raise HTTPException(404, "Client not found")

    # =========================
    # RBAC
    # =========================
    client_user_id = rows[0][9]

    if role in ["agency_owner", "ops_admin"]:
        pass

    elif role == "project_manager":
        check = db.execute(text("""
            SELECT 1 FROM projects
            WHERE project_manager_id = :uid AND client_id = :cid
        """), {"uid": user_id, "cid": id}).fetchone()

        if not check:
            raise HTTPException(403, "Access denied")

    elif role == "team_member":
        check = db.execute(text("""
            SELECT 1 FROM project_team_members ptm
            JOIN projects p ON p.id = ptm.project_id
            WHERE ptm.user_id = :uid AND p.client_id = :cid
        """), {"uid": user_id, "cid": id}).fetchone()

        if not check:
            raise HTTPException(403, "Access denied")

    elif role == "client":
        if client_user_id != user_id:
            raise HTTPException(403, "Access denied")

    # =========================
    # Build Response
    # =========================
    client = rows[0]

    projects = [
        {"id": r[10], "name": r[11], "status": r[12]}
        for r in rows if r[10] is not None
    ]

    return {
        "id": client[0],
        "name": client[1],
        "industry": client[2],
        "contactName": client[3],
        "contactEmail": client[4],
        "contactPhone": client[5],
        "address": client[6],
        "status": client[7],
        "since": client[8],
        "userId": client[9],
        "projects": projects
    }




class ClientUpdate(BaseModel):
    name: Optional[str] = None
    industry: Optional[str] = None
    contactName: Optional[str] = None
    contactEmail: Optional[EmailStr] = None
    contactPhone: Optional[str] = None
    address: Optional[str] = None
    status: Optional[str] = None
    userId: Optional[str] = None


@router.patch(
    "/{id}",
    summary="Update client",
    openapi_extra={"x-user-stories": "Story 1.1 - Structured Project Creation, Story 3.3 - Client Data Isolation"},
)
def update_client(
    id: str,
    payload: ClientUpdate,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    # =========================
    # RBAC
    # =========================
    if current_user["role"] not in ["agency_owner", "ops_admin"]:
        raise HTTPException(403, "Only agency owners and ops admins can update clients")

    # =========================
    # Validate status
    # =========================
    if payload.status and payload.status not in ["active", "inactive"]:
        raise HTTPException(400, "Invalid status value")

    # =========================
    # Validate userId
    # =========================
    
    # check user role is client
    if payload.userId:
        user_check = db.execute(
            text("SELECT role FROM users WHERE id = :id"),
            {"id": payload.userId}
        ).fetchone()

        if not user_check:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid userId"
            )

        print(user_check)

        if user_check[0] != "client":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"userId must belong to a user with role 'client' (Found role: {user_check[0]})"
            )


    # =========================
    # Update Query
    # =========================
    result = db.execute(text("""
        UPDATE clients
        SET name = COALESCE(:name, name),
            industry = COALESCE(:industry, industry),
            contact_name = COALESCE(:contactName, contact_name),
            contact_email = COALESCE(:contactEmail, contact_email),
            contact_phone = COALESCE(:contactPhone, contact_phone),
            address = COALESCE(:address, address),
            status = COALESCE(:status, status),
            user_id = COALESCE(:userId, user_id)
        WHERE id = :id
        RETURNING id, name, industry, contact_name, contact_email,
                  contact_phone, address, status, since, user_id
    """), {
        "id": id,
        "name": payload.name,
        "industry": payload.industry,
        "contactName": payload.contactName,
        "contactEmail": payload.contactEmail,
        "contactPhone": payload.contactPhone,
        "address": payload.address,
        "status": payload.status,
        "userId": payload.userId
    })

    row = result.fetchone()

    if not row:
        raise HTTPException(404, "Client not found")

    db.commit()

    return {
        "id": row[0],
        "name": row[1],
        "industry": row[2],
        "contactName": row[3],
        "contactEmail": row[4],
        "contactPhone": row[5],
        "address": row[6],
        "status": row[7],
        "since": row[8],
        "userId": row[9],
    }







@router.delete(
    "/{id}",
    summary="Delete client",
    openapi_extra={"x-user-stories": "Story 1.1 - Structured Project Creation, Story 3.3 - Client Data Isolation"},
)
def delete_client(
    id: str,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """
    Delete a client.

    Rules:
    - Only agency_owner can delete
    - Cannot delete if active projects exist

    Errors:
    401: Not authenticated
    403: Only agency owners allowed
    404: Client not found
    400: Active projects exist
    """

    # =========================
    # RBAC
    # =========================
    if current_user["role"] != "agency_owner":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only agency owners can delete clients"
        )

    # =========================
    # Check client exists
    # =========================
    client_check = db.execute(
        text("SELECT 1 FROM clients WHERE id = :id"),
        {"id": id}
    ).fetchone()

    if not client_check:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Client not found"
        )

    # =========================
    # Check active projects
    # =========================
    active_projects = db.execute(
        text("""
            SELECT COUNT(*) 
            FROM projects 
            WHERE client_id = :id 
            AND status NOT IN ('completed', 'cancelled')
        """),
        {"id": id}
    ).scalar()

    if active_projects > 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete client with active projects"
        )

    # =========================
    # Delete client
    # =========================
    db.execute(
        text("DELETE FROM clients WHERE id = :id"),
        {"id": id}
    )

    db.commit()

    return {
        "message": "Client deleted successfully"
    }
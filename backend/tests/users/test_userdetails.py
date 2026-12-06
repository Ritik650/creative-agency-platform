import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.auth.jwt import create_access_token

client = TestClient(app)

def get_auth_cookie(user_id: str, role: str):
    token = create_access_token({"sub": user_id, "role": role})
    return {"access_token": token}

def test_get_user_by_id_as_owner():
    """Agency owner can look up any user by ID."""
    cookies = get_auth_cookie("usr_001", "agency_owner")
    client.cookies.update(cookies)
    response = client.get("/api/users/userdetails", params={"id": "usr_005"})
    client.cookies.clear()
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == "usr_005"
    assert data["email"] == "team@agency.com"
    assert data["name"] == "Arjun Reddy"

def test_get_user_by_email_as_owner():
    """Agency owner can look up any user by email."""
    cookies = get_auth_cookie("usr_001", "agency_owner")
    client.cookies.update(cookies)
    response = client.get("/api/users/userdetails", params={"email": "team@agency.com"})
    client.cookies.clear()
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == "usr_005"

def test_get_user_by_name_as_owner():
    """Agency owner can look up any user by name."""
    cookies = get_auth_cookie("usr_001", "agency_owner")
    client.cookies.update(cookies)
    response = client.get("/api/users/userdetails", params={"name": "Arjun Reddy"})
    client.cookies.clear()
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == "usr_005"

def test_get_user_as_pm_success():
    """Project manager can look up a team member on their project."""
    # Vikram Patel (usr_003) manages prj_001, Arjun Reddy (usr_005) is on prj_001
    cookies = get_auth_cookie("usr_003", "project_manager")
    client.cookies.update(cookies)
    response = client.get("/api/users/userdetails", params={"id": "usr_005"})
    client.cookies.clear()
    assert response.status_code == 200
    assert response.json()["id"] == "usr_005"

def test_get_user_as_pm_forbidden():
    """Project manager cannot look up a user not on their project."""
    # Vikram Patel (usr_003) does NOT manage prj_002, Amit Joshi (usr_013) is only on prj_002 and prj_004
    cookies = get_auth_cookie("usr_003", "project_manager")
    client.cookies.update(cookies)
    response = client.get("/api/users/userdetails", params={"id": "usr_013"})
    client.cookies.clear()
    assert response.status_code == 403
    assert "Insufficient permissions" in response.json()["detail"]

def test_get_self_as_pm():
    """Project manager can look up themselves."""
    cookies = get_auth_cookie("usr_003", "project_manager")
    client.cookies.update(cookies)
    response = client.get("/api/users/userdetails", params={"id": "usr_003"})
    client.cookies.clear()
    assert response.status_code == 200
    assert response.json()["id"] == "usr_003"

def test_get_user_as_team_member_forbidden():
    """Team member cannot look up other users."""
    cookies = get_auth_cookie("usr_005", "team_member")
    client.cookies.update(cookies)
    response = client.get("/api/users/userdetails", params={"id": "usr_001"})
    client.cookies.clear()
    assert response.status_code == 403

def test_get_user_unauthenticated():
    """Unauthenticated request returns 401."""
    response = client.get("/api/users/userdetails", params={"id": "usr_005"})
    assert response.status_code == 401

def test_get_user_not_found():
    """Looking up a non-existent user returns 404."""
    cookies = get_auth_cookie("usr_001", "agency_owner")
    client.cookies.update(cookies)
    response = client.get("/api/users/userdetails", params={"id": "non_existent"})
    client.cookies.clear()
    assert response.status_code == 404
    assert response.json()["detail"] == "User not found"

def test_get_user_no_params():
    """Request without any identifier returns 400."""
    cookies = get_auth_cookie("usr_001", "agency_owner")
    client.cookies.update(cookies)
    response = client.get("/api/users/userdetails")
    client.cookies.clear()
    assert response.status_code == 400
    assert "At least one identifier" in response.json()["detail"]


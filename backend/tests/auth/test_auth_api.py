import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_login_success():
    """Test successful login with valid credentials."""
    response = client.post(
        "/api/auth/login",
        json={"email": "owner@agency.com", "password": "123456"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["message"] == "Login successful"
    assert data["user"]["email"] == "owner@agency.com"
    assert data["user"]["role"] == "agency_owner"
    
    # Check if cookie is set
    assert "access_token" in response.cookies
    client.cookies.clear()

def test_login_invalid_email():
    """Test login with non-existent email."""
    response = client.post(
        "/api/auth/login",
        json={"email": "nonexistent@agency.com", "password": "123456"}
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password"

def test_login_invalid_password():
    """Test login with incorrect password."""
    response = client.post(
        "/api/auth/login",
        json={"email": "owner@agency.com", "password": "wrongpassword"}
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password"

def test_get_me_authenticated():
    """Test getting current user info when authenticated."""
    # First login to get the cookie
    client.post(
        "/api/auth/login",
        json={"email": "pm@agency.com", "password": "123456"}
    )
    
    response = client.get("/api/auth/me")
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "pm@agency.com"
    assert data["role"] == "project_manager"
    client.cookies.clear()

def test_get_me_unauthenticated():
    """Test getting current user info when not authenticated."""
    client.cookies.clear()
    response = client.get("/api/auth/me")
    assert response.status_code == 401

def test_get_profile_authenticated():
    """Test getting full profile when authenticated."""
    client.post(
        "/api/auth/login",
        json={"email": "team@agency.com", "password": "123456"}
    )
    
    response = client.get("/api/auth/profile")
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "team@agency.com"
    assert "weekly_capacity" in data
    assert "job_title" in data
    client.cookies.clear()

def test_logout():
    """Test logging out clears the cookie."""
    # Login first
    client.post(
        "/api/auth/login",
        json={"email": "owner@agency.com", "password": "123456"}
    )
    assert "access_token" in client.cookies
    
    # Logout
    response = client.post("/api/auth/logout")
    assert response.status_code == 200
    assert response.json()["message"] == "Logout successful"
    assert "access_token" not in client.cookies

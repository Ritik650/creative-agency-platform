"""
Tests for the update user API endpoint.

This module tests the PATCH /api/users/{user_id} endpoint.
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.auth.jwt import create_access_token

client = TestClient(app)


def get_auth_cookie(user_id: str, role: str) -> dict:
    """Create an authentication cookie for testing."""
    token = create_access_token({"sub": user_id, "role": role})
    return {"access_token": token}


class TestUpdateUserAuthorization:
    """Tests for authorization on the update user endpoint."""

    def test_update_user_as_agency_owner(self):
        """Agency owner can update any user."""
        cookies = get_auth_cookie("usr_001", "agency_owner")
        client.cookies.update(cookies)
        response = client.patch(
            "/api/users/usr_005",
            json={"name": "Updated Name"},
        )
        client.cookies.clear()
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Updated Name"
        # Restore original name
        client.cookies.update(cookies)
        client.patch("/api/users/usr_005", json={"name": "Arjun Reddy"})
        client.cookies.clear()

    def test_update_user_as_ops_admin(self):
        """Ops admin can update any user."""
        cookies = get_auth_cookie("usr_002", "ops_admin")
        client.cookies.update(cookies)
        response = client.patch(
            "/api/users/usr_006",
            json={"name": "Updated Developer"},
        )
        client.cookies.clear()
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Updated Developer"
        # Restore original name
        client.cookies.update(cookies)
        client.patch("/api/users/usr_006", json={"name": "Karthik Iyer"})
        client.cookies.clear()

    def test_update_user_as_project_manager_forbidden(self):
        """Project manager cannot update users."""
        cookies = get_auth_cookie("usr_003", "project_manager")
        client.cookies.update(cookies)
        response = client.patch(
            "/api/users/usr_005",
            json={"name": "Should Not Work"},
        )
        client.cookies.clear()
        assert response.status_code == 403
        assert "Insufficient permissions" in response.json()["detail"]

    def test_update_user_as_team_member_forbidden(self):
        """Team member cannot update users."""
        cookies = get_auth_cookie("usr_005", "team_member")
        client.cookies.update(cookies)
        response = client.patch(
            "/api/users/usr_006",
            json={"name": "Should Not Work"},
        )
        client.cookies.clear()
        assert response.status_code == 403

    def test_update_user_as_client_forbidden(self):
        """Client cannot update users."""
        cookies = get_auth_cookie("usr_009", "client")
        client.cookies.update(cookies)
        response = client.patch(
            "/api/users/usr_005",
            json={"name": "Should Not Work"},
        )
        client.cookies.clear()
        assert response.status_code == 403

    def test_update_user_unauthenticated(self):
        """Unauthenticated request returns 401."""
        response = client.patch(
            "/api/users/usr_005",
            json={"name": "Should Not Work"},
        )
        assert response.status_code == 401


class TestUpdateUserFields:
    """Tests for updating individual user fields."""

    def test_update_user_name(self):
        """Update only the user's name."""
        cookies = get_auth_cookie("usr_001", "agency_owner")
        client.cookies.update(cookies)
        response = client.patch(
            "/api/users/usr_005",
            json={"name": "New Name"},
        )
        client.cookies.clear()
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "New Name"
        # Restore
        client.cookies.update(cookies)
        client.patch("/api/users/usr_005", json={"name": "Arjun Reddy"})
        client.cookies.clear()

    def test_update_user_email(self):
        """Update only the user's email."""
        cookies = get_auth_cookie("usr_001", "agency_owner")
        client.cookies.update(cookies)
        response = client.patch(
            "/api/users/usr_005",
            json={"email": "newemail@agency.com"},
        )
        client.cookies.clear()
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == "newemail@agency.com"
        # Restore
        client.cookies.update(cookies)
        client.patch("/api/users/usr_005", json={"email": "team@agency.com"})
        client.cookies.clear()

    def test_update_user_role(self):
        """Update only the user's role."""
        cookies = get_auth_cookie("usr_001", "agency_owner")
        client.cookies.update(cookies)
        response = client.patch(
            "/api/users/usr_005",
            json={"role": "project_manager"},
        )
        client.cookies.clear()
        assert response.status_code == 200
        data = response.json()
        assert data["role"] == "project_manager"
        # Restore
        client.cookies.update(cookies)
        client.patch("/api/users/usr_005", json={"role": "team_member"})
        client.cookies.clear()

    def test_update_user_job_title(self):
        """Update only the user's job title."""
        cookies = get_auth_cookie("usr_001", "agency_owner")
        client.cookies.update(cookies)
        response = client.patch(
            "/api/users/usr_005",
            json={"job_title": "Senior Designer"},
        )
        client.cookies.clear()
        assert response.status_code == 200
        data = response.json()
        assert data["job_title"] == "Senior Designer"
        # Restore
        client.cookies.update(cookies)
        client.patch("/api/users/usr_005", json={"job_title": "Designer"})
        client.cookies.clear()

    def test_update_user_weekly_capacity(self):
        """Update only the user's weekly capacity."""
        cookies = get_auth_cookie("usr_001", "agency_owner")
        client.cookies.update(cookies)
        response = client.patch(
            "/api/users/usr_005",
            json={"weekly_capacity": 40},
        )
        client.cookies.clear()
        assert response.status_code == 200
        data = response.json()
        assert data["weekly_capacity"] == 40
        # Restore
        client.cookies.update(cookies)
        client.patch("/api/users/usr_005", json={"weekly_capacity": 48})
        client.cookies.clear()

    def test_update_multiple_fields(self):
        """Update multiple fields at once."""
        cookies = get_auth_cookie("usr_001", "agency_owner")
        client.cookies.update(cookies)
        response = client.patch(
            "/api/users/usr_005",
            json={
                "name": "Multi Update",
                "job_title": "Lead Designer",
                "weekly_capacity": 32,
            },
        )
        client.cookies.clear()
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Multi Update"
        assert data["job_title"] == "Lead Designer"
        assert data["weekly_capacity"] == 32
        # Restore
        client.cookies.update(cookies)
        client.patch(
            "/api/users/usr_005",
            json={
                "name": "Arjun Reddy",
                "job_title": "Designer",
                "weekly_capacity": 48,
            },
        )
        client.cookies.clear()

    def test_update_self_as_admin(self):
        """Admin can update their own profile."""
        cookies = get_auth_cookie("usr_001", "agency_owner")
        client.cookies.update(cookies)
        response = client.patch(
            "/api/users/usr_001",
            json={"name": "Updated Owner"},
        )
        client.cookies.clear()
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Updated Owner"
        # Restore
        client.cookies.update(cookies)
        client.patch("/api/users/usr_001", json={"name": "Rajesh Menon"})
        client.cookies.clear()


class TestUpdateUserValidation:
    """Tests for input validation on the update user endpoint."""

    def test_update_empty_name(self):
        """Empty name should return 422."""
        cookies = get_auth_cookie("usr_001", "agency_owner")
        client.cookies.update(cookies)
        response = client.patch(
            "/api/users/usr_005",
            json={"name": "   "},
        )
        client.cookies.clear()
        assert response.status_code == 422  # Validation error

    def test_update_invalid_role(self):
        """Invalid role should return 422."""
        cookies = get_auth_cookie("usr_001", "agency_owner")
        client.cookies.update(cookies)
        response = client.patch(
            "/api/users/usr_005",
            json={"role": "invalid_role"},
        )
        client.cookies.clear()
        assert response.status_code == 422  # Validation error

    def test_update_negative_capacity(self):
        """Negative weekly capacity should return 422."""
        cookies = get_auth_cookie("usr_001", "agency_owner")
        client.cookies.update(cookies)
        response = client.patch(
            "/api/users/usr_005",
            json={"weekly_capacity": -10},
        )
        client.cookies.clear()
        assert response.status_code == 422  # Validation error

    def test_update_zero_capacity(self):
        """Zero weekly capacity should return 422."""
        cookies = get_auth_cookie("usr_001", "agency_owner")
        client.cookies.update(cookies)
        response = client.patch(
            "/api/users/usr_005",
            json={"weekly_capacity": 0},
        )
        client.cookies.clear()
        assert response.status_code == 422  # Validation error

    def test_update_no_fields(self):
        """No fields provided should return 400."""
        cookies = get_auth_cookie("usr_001", "agency_owner")
        client.cookies.update(cookies)
        response = client.patch(
            "/api/users/usr_005",
            json={},
        )
        client.cookies.clear()
        assert response.status_code == 400
        assert "At least one field" in response.json()["detail"]

    def test_update_duplicate_email(self):
        """Duplicate email should return 409."""
        cookies = get_auth_cookie("usr_001", "agency_owner")
        client.cookies.update(cookies)
        # usr_005 trying to use usr_006's email
        response = client.patch(
            "/api/users/usr_005",
            json={"email": "dev@agency.com"},
        )
        client.cookies.clear()
        assert response.status_code == 409
        assert "already in use" in response.json()["detail"].lower()

    def test_update_user_not_found(self):
        """Updating non-existent user should return 404."""
        cookies = get_auth_cookie("usr_001", "agency_owner")
        client.cookies.update(cookies)
        response = client.patch(
            "/api/users/non_existent_user",
            json={"name": "Should Not Work"},
        )
        client.cookies.clear()
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()


class TestUpdateUserJobTitle:
    """Tests for job title specific behavior."""

    def test_update_job_title_to_null(self):
        """Job title can be set to null to clear it."""
        cookies = get_auth_cookie("usr_001", "agency_owner")
        client.cookies.update(cookies)
        # First set a job title
        client.patch("/api/users/usr_005", json={"job_title": "Temp Title"})
        # Then clear it
        response = client.patch(
            "/api/users/usr_005",
            json={"job_title": None},
        )
        client.cookies.clear()
        assert response.status_code == 200
        data = response.json()
        assert data["job_title"] is None
        # Restore
        client.cookies.update(cookies)
        client.patch("/api/users/usr_005", json={"job_title": "Designer"})
        client.cookies.clear()
    def test_update_job_title_empty_string_becomes_null(self):
        """Empty string for job title should be treated as null."""
        cookies = get_auth_cookie("usr_001", "agency_owner")
        client.cookies.update(cookies)
        response = client.patch(
            "/api/users/usr_005",
            json={"job_title": ""},
        )
        client.cookies.clear()
        assert response.status_code == 200
        # Restore
        client.cookies.update(cookies)
        client.patch("/api/users/usr_005", json={"job_title": "Designer"})
        client.cookies.clear()


class TestUpdateUserAllRoles:
    """Tests for updating to each valid role."""

    def test_update_to_agency_owner(self):
        """Can update user role to agency_owner."""
        cookies = get_auth_cookie("usr_001", "agency_owner")
        client.cookies.update(cookies)
        response = client.patch(
            "/api/users/usr_005",
            json={"role": "agency_owner"},
        )
        client.cookies.clear()
        assert response.status_code == 200
        # Restore
        client.cookies.update(cookies)
        client.patch("/api/users/usr_005", json={"role": "team_member"})
        client.cookies.clear()

    def test_update_to_ops_admin(self):
        """Can update user role to ops_admin."""
        cookies = get_auth_cookie("usr_001", "agency_owner")
        client.cookies.update(cookies)
        response = client.patch(
            "/api/users/usr_005",
            json={"role": "ops_admin"},
        )
        client.cookies.clear()
        assert response.status_code == 200
        # Restore
        client.cookies.update(cookies)
        client.patch("/api/users/usr_005", json={"role": "team_member"})
        client.cookies.clear()

    def test_update_to_project_manager(self):
        """Can update user role to project_manager."""
        cookies = get_auth_cookie("usr_001", "agency_owner")
        client.cookies.update(cookies)
        response = client.patch(
            "/api/users/usr_005",
            json={"role": "project_manager"},
        )
        client.cookies.clear()
        assert response.status_code == 200
        # Restore
        client.cookies.update(cookies)
        client.patch("/api/users/usr_005", json={"role": "team_member"})
        client.cookies.clear()

    def test_update_to_team_member(self):
        """Can update user role to team_member."""
        cookies = get_auth_cookie("usr_001", "agency_owner")
        client.cookies.update(cookies)
        # First change to something else
        client.patch("/api/users/usr_005", json={"role": "project_manager"})
        # Then back to team_member
        response = client.patch(
            "/api/users/usr_005",
            json={"role": "team_member"},
        )
        client.cookies.clear()
        assert response.status_code == 200

    def test_update_to_client(self):
        """Can update user role to client."""
        cookies = get_auth_cookie("usr_001", "agency_owner")
        client.cookies.update(cookies)
        response = client.patch(
            "/api/users/usr_005",
            json={"role": "client"},
        )
        client.cookies.clear()
        assert response.status_code == 200
        # Restore
        client.cookies.update(cookies)
        client.patch("/api/users/usr_005", json={"role": "team_member"})
        client.cookies.clear()

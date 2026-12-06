"""
Tests for the Project Creation List API endpoints.

Tests cover:
- List clients
- List project managers
- List team members

All endpoints test authentication and role-based access control.
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def login(email: str, password: str = "123456"):
    """Login and set cookies on the client instance."""
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, f"Login failed for {email}"


def list_clients():
    """List clients for project creation."""
    return client.get("/api/projects/clients")


def list_project_managers():
    """List project managers for project creation."""
    return client.get("/api/projects/project-managers")


def list_team_members():
    """List team members for project creation."""
    return client.get("/api/projects/team-members")


class TestListClientsAuthentication:
    """Tests for list clients authentication."""

    def test_unauthenticated_request_returns_401(self):
        """Test that unauthenticated requests return 401."""
        client.cookies.clear()
        response = list_clients()
        assert response.status_code == 401


class TestListClientsRBAC:
    """Tests for list clients role-based access control."""

    def test_agency_owner_can_list_clients(self):
        """Test that agency_owner can list clients."""
        login("owner@agency.com")
        response = list_clients()
        assert response.status_code == 200
        client.cookies.clear()

    def test_ops_admin_can_list_clients(self):
        """Test that ops_admin can list clients."""
        login("ops@agency.com")
        response = list_clients()
        assert response.status_code == 200
        client.cookies.clear()

    def test_project_manager_can_list_clients(self):
        """Test that project_manager can list clients."""
        login("pm@agency.com")
        response = list_clients()
        assert response.status_code == 200
        client.cookies.clear()

    def test_team_member_can_list_clients(self):
        """Test that team_member can list clients."""
        login("team@agency.com")
        response = list_clients()
        assert response.status_code == 200
        client.cookies.clear()

    def test_client_cannot_list_clients(self):
        """Test that client cannot list clients."""
        login("client@agency.com")
        response = list_clients()
        assert response.status_code == 403
        client.cookies.clear()


class TestListClientsResponse:
    """Tests for list clients response structure."""

    def test_response_has_success_field(self):
        """Test that response has success field."""
        login("owner@agency.com")
        response = list_clients()
        assert response.status_code == 200
        data = response.json()
        assert "success" in data
        assert data["success"] is True
        client.cookies.clear()

    def test_response_has_clients_array(self):
        """Test that response has clients array."""
        login("owner@agency.com")
        response = list_clients()
        assert response.status_code == 200
        data = response.json()
        assert "clients" in data
        assert isinstance(data["clients"], list)
        client.cookies.clear()

    def test_response_has_total_field(self):
        """Test that response has total field."""
        login("owner@agency.com")
        response = list_clients()
        assert response.status_code == 200
        data = response.json()
        assert "total" in data
        assert isinstance(data["total"], int)
        client.cookies.clear()

    def test_client_item_has_required_fields(self):
        """Test that client items have required fields."""
        login("owner@agency.com")
        response = list_clients()
        assert response.status_code == 200
        data = response.json()
        if data["clients"]:
            client_item = data["clients"][0]
            assert "id" in client_item
            assert "name" in client_item
            assert "industry" in client_item
        client.cookies.clear()

    def test_returns_all_clients_for_agency_owner(self):
        """Test that agency_owner sees all clients."""
        login("owner@agency.com")
        response = list_clients()
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 4
        client.cookies.clear()


class TestListProjectManagersAuthentication:
    """Tests for list project managers authentication."""

    def test_unauthenticated_request_returns_401(self):
        """Test that unauthenticated requests return 401."""
        client.cookies.clear()
        response = list_project_managers()
        assert response.status_code == 401


class TestListProjectManagersRBAC:
    """Tests for list project managers role-based access control."""

    def test_agency_owner_can_list_pms(self):
        """Test that agency_owner can list project managers."""
        login("owner@agency.com")
        response = list_project_managers()
        assert response.status_code == 200
        client.cookies.clear()

    def test_ops_admin_can_list_pms(self):
        """Test that ops_admin can list project managers."""
        login("ops@agency.com")
        response = list_project_managers()
        assert response.status_code == 200
        client.cookies.clear()

    def test_project_manager_can_list_pms(self):
        """Test that project_manager can list project managers."""
        login("pm@agency.com")
        response = list_project_managers()
        assert response.status_code == 200
        client.cookies.clear()

    def test_team_member_cannot_list_pms(self):
        """Test that team_member cannot list project managers."""
        login("team@agency.com")
        response = list_project_managers()
        assert response.status_code == 403
        client.cookies.clear()

    def test_client_cannot_list_pms(self):
        """Test that client cannot list project managers."""
        login("client@agency.com")
        response = list_project_managers()
        assert response.status_code == 403
        client.cookies.clear()


class TestListProjectManagersResponse:
    """Tests for list project managers response structure."""

    def test_response_has_success_field(self):
        """Test that response has success field."""
        login("owner@agency.com")
        response = list_project_managers()
        assert response.status_code == 200
        data = response.json()
        assert "success" in data
        assert data["success"] is True
        client.cookies.clear()

    def test_response_has_project_managers_array(self):
        """Test that response has projectManagers array."""
        login("owner@agency.com")
        response = list_project_managers()
        assert response.status_code == 200
        data = response.json()
        assert "projectManagers" in data
        assert isinstance(data["projectManagers"], list)
        client.cookies.clear()

    def test_response_has_total_field(self):
        """Test that response has total field."""
        login("owner@agency.com")
        response = list_project_managers()
        assert response.status_code == 200
        data = response.json()
        assert "total" in data
        assert isinstance(data["total"], int)
        client.cookies.clear()

    def test_pm_item_has_required_fields(self):
        """Test that PM items have required fields."""
        login("owner@agency.com")
        response = list_project_managers()
        assert response.status_code == 200
        data = response.json()
        if data["projectManagers"]:
            pm = data["projectManagers"][0]
            assert "id" in pm
            assert "name" in pm
            assert "email" in pm
            assert "role" in pm
        client.cookies.clear()

    def test_all_returned_users_are_project_managers(self):
        """Test that all returned users have project_manager role."""
        login("owner@agency.com")
        response = list_project_managers()
        assert response.status_code == 200
        data = response.json()
        for pm in data["projectManagers"]:
            assert pm["role"] == "project_manager"
        client.cookies.clear()

    def test_agency_owner_sees_all_pms(self):
        """Test that agency_owner sees all project managers."""
        login("owner@agency.com")
        response = list_project_managers()
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 2
        client.cookies.clear()

    def test_pm_sees_only_themselves(self):
        """Test that project_manager sees only themselves."""
        login("pm@agency.com")
        response = list_project_managers()
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 1
        assert data["projectManagers"][0]["email"] == "pm@agency.com"
        client.cookies.clear()


class TestListTeamMembersAuthentication:
    """Tests for list team members authentication."""

    def test_unauthenticated_request_returns_401(self):
        """Test that unauthenticated requests return 401."""
        client.cookies.clear()
        response = list_team_members()
        assert response.status_code == 401


class TestListTeamMembersRBAC:
    """Tests for list team members role-based access control."""

    def test_agency_owner_can_list_team_members(self):
        """Test that agency_owner can list team members."""
        login("owner@agency.com")
        response = list_team_members()
        assert response.status_code == 200
        client.cookies.clear()

    def test_ops_admin_can_list_team_members(self):
        """Test that ops_admin can list team members."""
        login("ops@agency.com")
        response = list_team_members()
        assert response.status_code == 200
        client.cookies.clear()

    def test_project_manager_can_list_team_members(self):
        """Test that project_manager can list team members."""
        login("pm@agency.com")
        response = list_team_members()
        assert response.status_code == 200
        client.cookies.clear()

    def test_team_member_cannot_list_team_members(self):
        """Test that team_member cannot list team members."""
        login("team@agency.com")
        response = list_team_members()
        assert response.status_code == 403
        client.cookies.clear()

    def test_client_cannot_list_team_members(self):
        """Test that client cannot list team members."""
        login("client@agency.com")
        response = list_team_members()
        assert response.status_code == 403
        client.cookies.clear()


class TestListTeamMembersResponse:
    """Tests for list team members response structure."""

    def test_response_has_success_field(self):
        """Test that response has success field."""
        login("owner@agency.com")
        response = list_team_members()
        assert response.status_code == 200
        data = response.json()
        assert "success" in data
        assert data["success"] is True
        client.cookies.clear()

    def test_response_has_team_members_array(self):
        """Test that response has teamMembers array."""
        login("owner@agency.com")
        response = list_team_members()
        assert response.status_code == 200
        data = response.json()
        assert "teamMembers" in data
        assert isinstance(data["teamMembers"], list)
        client.cookies.clear()

    def test_response_has_total_field(self):
        """Test that response has total field."""
        login("owner@agency.com")
        response = list_team_members()
        assert response.status_code == 200
        data = response.json()
        assert "total" in data
        assert isinstance(data["total"], int)
        client.cookies.clear()

    def test_team_member_item_has_required_fields(self):
        """Test that team member items have required fields."""
        login("owner@agency.com")
        response = list_team_members()
        assert response.status_code == 200
        data = response.json()
        if data["teamMembers"]:
            member = data["teamMembers"][0]
            assert "id" in member
            assert "name" in member
            assert "email" in member
            assert "role" in member
        client.cookies.clear()

    def test_all_returned_users_are_team_members(self):
        """Test that all returned users have team_member role."""
        login("owner@agency.com")
        response = list_team_members()
        assert response.status_code == 200
        data = response.json()
        for member in data["teamMembers"]:
            assert member["role"] == "team_member"
        client.cookies.clear()

    def test_agency_owner_sees_all_team_members(self):
        """Test that agency_owner sees all team members."""
        login("owner@agency.com")
        response = list_team_members()
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 8
        client.cookies.clear()

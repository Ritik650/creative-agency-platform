"""
Tests for the Project Creation API endpoint.

Tests cover:
- Authentication
- Role-based access control
- Request validation
- Successful project creation
- Error handling (client not found, PM not found, duplicate, etc.)
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def login(email: str, password: str = "123456"):
    """Login and set cookies on the client instance."""
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, f"Login failed for {email}"


def create_project(payload: dict):
    """Create a new project."""
    return client.post("/api/projects/create", json=payload)


class TestAuthentication:
    """Tests for authentication requirements."""

    def test_unauthenticated_request_returns_401(self):
        """Test that unauthenticated requests return 401."""
        client.cookies.clear()
        payload = {
            "name": "Test Project",
            "clientId": "cli_001",
            "projectManagerId": "usr_003",
            "startDate": "2026-04-01",
            "endDate": "2026-05-01",
            "totalBudget": 100000,
        }
        response = create_project(payload)
        assert response.status_code == 401


class TestRoleBasedAccessControl:
    """Tests for role-based access control."""

    def test_agency_owner_can_create_project(self):
        """Test that agency_owner can create projects."""
        login("owner@agency.com")
        payload = {
            "name": "Test Project Owner",
            "description": "Test project created by agency owner",
            "clientId": "cli_001",
            "projectManagerId": "usr_003",
            "teamMemberIds": ["usr_005"],
            "status": "planning",
            "priority": "medium",
            "startDate": "2026-04-01",
            "endDate": "2026-05-01",
            "totalBudget": 100000,
            "currency": "INR",
            "tags": ["test"],
        }
        response = create_project(payload)
        assert response.status_code == 201
        client.cookies.clear()

    def test_ops_admin_can_create_project(self):
        """Test that ops_admin can create projects."""
        login("ops@agency.com")
        payload = {
            "name": "Test Project Ops",
            "description": "Test project created by ops admin",
            "clientId": "cli_001",
            "projectManagerId": "usr_003",
            "startDate": "2026-04-01",
            "endDate": "2026-05-01",
            "totalBudget": 100000,
        }
        response = create_project(payload)
        assert response.status_code == 201
        client.cookies.clear()

    def test_project_manager_can_create_project(self):
        """Test that project_manager can create projects."""
        login("pm@agency.com")
        payload = {
            "name": "Test Project PM",
            "description": "Test project created by project manager",
            "clientId": "cli_001",
            "projectManagerId": "usr_003",
            "startDate": "2026-04-01",
            "endDate": "2026-05-01",
            "totalBudget": 100000,
        }
        response = create_project(payload)
        assert response.status_code == 201
        client.cookies.clear()

    def test_team_member_cannot_create_project(self):
        """Test that team_member cannot create projects."""
        login("team@agency.com")
        payload = {
            "name": "Test Project Team",
            "clientId": "cli_001",
            "projectManagerId": "usr_003",
            "startDate": "2026-04-01",
            "endDate": "2026-05-01",
            "totalBudget": 100000,
        }
        response = create_project(payload)
        assert response.status_code == 403
        client.cookies.clear()

    def test_client_cannot_create_project(self):
        """Test that client cannot create projects."""
        login("client@agency.com")
        payload = {
            "name": "Test Project Client",
            "clientId": "cli_001",
            "projectManagerId": "usr_003",
            "startDate": "2026-04-01",
            "endDate": "2026-05-01",
            "totalBudget": 100000,
        }
        response = create_project(payload)
        assert response.status_code == 403
        client.cookies.clear()


class TestRequestValidation:
    """Tests for request validation."""

    def test_missing_name_returns_422(self):
        """Test that missing name returns validation error."""
        login("owner@agency.com")
        payload = {
            "clientId": "cli_001",
            "projectManagerId": "usr_003",
            "startDate": "2026-04-01",
            "endDate": "2026-05-01",
            "totalBudget": 100000,
        }
        response = create_project(payload)
        assert response.status_code == 422
        client.cookies.clear()

    def test_missing_client_id_returns_422(self):
        """Test that missing clientId returns validation error."""
        login("owner@agency.com")
        payload = {
            "name": "Test Project",
            "projectManagerId": "usr_003",
            "startDate": "2026-04-01",
            "endDate": "2026-05-01",
            "totalBudget": 100000,
        }
        response = create_project(payload)
        assert response.status_code == 422
        client.cookies.clear()

    def test_missing_project_manager_id_returns_422(self):
        """Test that missing projectManagerId returns validation error."""
        login("owner@agency.com")
        payload = {
            "name": "Test Project",
            "clientId": "cli_001",
            "startDate": "2026-04-01",
            "endDate": "2026-05-01",
            "totalBudget": 100000,
        }
        response = create_project(payload)
        assert response.status_code == 422
        client.cookies.clear()

    def test_negative_budget_returns_422(self):
        """Test that negative budget returns validation error."""
        login("owner@agency.com")
        payload = {
            "name": "Test Project",
            "clientId": "cli_001",
            "projectManagerId": "usr_003",
            "startDate": "2026-04-01",
            "endDate": "2026-05-01",
            "totalBudget": -100000,
        }
        response = create_project(payload)
        assert response.status_code == 422
        client.cookies.clear()

    def test_zero_budget_returns_422(self):
        """Test that zero budget returns validation error."""
        login("owner@agency.com")
        payload = {
            "name": "Test Project",
            "clientId": "cli_001",
            "projectManagerId": "usr_003",
            "startDate": "2026-04-01",
            "endDate": "2026-05-01",
            "totalBudget": 0,
        }
        response = create_project(payload)
        assert response.status_code == 422
        client.cookies.clear()

    def test_end_date_before_start_date_returns_400(self):
        """Test that end date before start date returns 400."""
        login("owner@agency.com")
        payload = {
            "name": "Test Project",
            "clientId": "cli_001",
            "projectManagerId": "usr_003",
            "startDate": "2026-05-01",
            "endDate": "2026-04-01",
            "totalBudget": 100000,
        }
        response = create_project(payload)
        assert response.status_code == 400
        assert "End date must be after start date" in response.json()["detail"]
        client.cookies.clear()

    def test_invalid_date_format_returns_400(self):
        """Test that invalid date format returns 400."""
        login("owner@agency.com")
        payload = {
            "name": "Test Project",
            "clientId": "cli_001",
            "projectManagerId": "usr_003",
            "startDate": "04-01-2026",
            "endDate": "2026-05-01",
            "totalBudget": 100000,
        }
        response = create_project(payload)
        assert response.status_code == 400
        assert "Invalid date format" in response.json()["detail"]
        client.cookies.clear()


class TestEntityValidation:
    """Tests for entity validation."""

    def test_nonexistent_client_returns_404(self):
        """Test that nonexistent client returns 404."""
        login("owner@agency.com")
        payload = {
            "name": "Test Project",
            "clientId": "cli_nonexistent",
            "projectManagerId": "usr_003",
            "startDate": "2026-04-01",
            "endDate": "2026-05-01",
            "totalBudget": 100000,
        }
        response = create_project(payload)
        assert response.status_code == 404
        assert "Client not found" in response.json()["detail"]
        client.cookies.clear()

    def test_nonexistent_project_manager_returns_404(self):
        """Test that nonexistent project manager returns 404."""
        login("owner@agency.com")
        payload = {
            "name": "Test Project",
            "clientId": "cli_001",
            "projectManagerId": "usr_nonexistent",
            "startDate": "2026-04-01",
            "endDate": "2026-05-01",
            "totalBudget": 100000,
        }
        response = create_project(payload)
        assert response.status_code == 404
        assert "Project manager not found" in response.json()["detail"]
        client.cookies.clear()

    def test_non_project_manager_user_returns_404(self):
        """Test that non-PM user as project manager returns 404."""
        login("owner@agency.com")
        payload = {
            "name": "Test Project",
            "clientId": "cli_001",
            "projectManagerId": "usr_005",
            "startDate": "2026-04-01",
            "endDate": "2026-05-01",
            "totalBudget": 100000,
        }
        response = create_project(payload)
        assert response.status_code == 404
        assert "Project manager not found" in response.json()["detail"]
        client.cookies.clear()


class TestDuplicateCheck:
    """Tests for duplicate project name check."""

    def test_duplicate_project_name_returns_409(self):
        """Test that duplicate project name returns 409."""
        login("owner@agency.com")
        payload = {
            "name": "NovaTech Dashboard Redesign",
            "clientId": "cli_001",
            "projectManagerId": "usr_003",
            "startDate": "2026-04-01",
            "endDate": "2026-05-01",
            "totalBudget": 100000,
        }
        response = create_project(payload)
        assert response.status_code == 409
        assert "already exists" in response.json()["detail"]
        client.cookies.clear()


class TestSuccessfulCreation:
    """Tests for successful project creation."""

    def test_create_project_returns_201(self):
        """Test that successful creation returns 201."""
        login("owner@agency.com")
        payload = {
            "name": "Unique Test Project 2026",
            "description": "A test project for unit testing",
            "clientId": "cli_001",
            "projectManagerId": "usr_003",
            "teamMemberIds": ["usr_005", "usr_006"],
            "status": "planning",
            "priority": "high",
            "startDate": "2026-04-01",
            "endDate": "2026-05-01",
            "totalBudget": 500000,
            "currency": "INR",
            "tags": ["test", "automated"],
        }
        response = create_project(payload)
        assert response.status_code == 201
        client.cookies.clear()

    def test_create_project_response_has_required_fields(self):
        """Test that response has all required fields."""
        login("owner@agency.com")
        payload = {
            "name": "Unique Test Project Fields 2026",
            "clientId": "cli_001",
            "projectManagerId": "usr_003",
            "startDate": "2026-04-01",
            "endDate": "2026-05-01",
            "totalBudget": 500000,
        }
        response = create_project(payload)
        assert response.status_code == 201
        data = response.json()
        assert "id" in data
        assert "name" in data
        assert "status" in data
        assert "priority" in data
        assert "createdAt" in data
        assert "updatedAt" in data
        assert data["name"] == "Unique Test Project Fields 2026"
        assert data["status"] == "planning"
        assert data["priority"] == "medium"
        client.cookies.clear()

    def test_create_project_with_team_members(self):
        """Test creating project with team members."""
        login("owner@agency.com")
        payload = {
            "name": "Unique Test Project Team 2026",
            "clientId": "cli_001",
            "projectManagerId": "usr_003",
            "teamMemberIds": ["usr_005", "usr_006", "usr_007"],
            "startDate": "2026-04-01",
            "endDate": "2026-05-01",
            "totalBudget": 500000,
        }
        response = create_project(payload)
        assert response.status_code == 201
        data = response.json()
        assert data["teamMemberIds"] == ["usr_005", "usr_006", "usr_007"]
        client.cookies.clear()

    def test_create_project_with_tags(self):
        """Test creating project with tags."""
        login("owner@agency.com")
        payload = {
            "name": "Unique Test Project Tags 2026",
            "clientId": "cli_001",
            "projectManagerId": "usr_003",
            "startDate": "2026-04-01",
            "endDate": "2026-05-01",
            "totalBudget": 500000,
            "tags": ["web", "design", "development"],
        }
        response = create_project(payload)
        assert response.status_code == 201
        data = response.json()
        assert data["tags"] == ["web", "design", "development"]
        client.cookies.clear()

    def test_create_project_with_different_status(self):
        """Test creating project with different status."""
        login("owner@agency.com")
        payload = {
            "name": "Unique Test Project Status 2026",
            "clientId": "cli_001",
            "projectManagerId": "usr_003",
            "status": "in_progress",
            "startDate": "2026-04-01",
            "endDate": "2026-05-01",
            "totalBudget": 500000,
        }
        response = create_project(payload)
        assert response.status_code == 201
        data = response.json()
        assert data["status"] == "in_progress"
        client.cookies.clear()

    def test_create_project_with_urgent_priority(self):
        """Test creating project with urgent priority."""
        login("owner@agency.com")
        payload = {
            "name": "Unique Test Project Urgent 2026",
            "clientId": "cli_001",
            "projectManagerId": "usr_003",
            "priority": "urgent",
            "startDate": "2026-04-01",
            "endDate": "2026-05-01",
            "totalBudget": 500000,
        }
        response = create_project(payload)
        assert response.status_code == 201
        data = response.json()
        assert data["priority"] == "urgent"
        client.cookies.clear()

    def test_create_project_generates_unique_id(self):
        """Test that each project gets a unique ID."""
        login("owner@agency.com")
        ids = []
        for i in range(3):
            payload = {
                "name": f"Unique Test Project ID {i} 2026",
                "clientId": "cli_001",
                "projectManagerId": "usr_003",
                "startDate": "2026-04-01",
                "endDate": "2026-05-01",
                "totalBudget": 100000,
            }
            response = create_project(payload)
            assert response.status_code == 201
            ids.append(response.json()["id"])
        assert len(set(ids)) == 3
        client.cookies.clear()

    def test_create_project_dates_are_iso_strings(self):
        """Test that dates in response are ISO format strings."""
        import re

        login("owner@agency.com")
        payload = {
            "name": "Unique Test Project Dates 2026",
            "clientId": "cli_001",
            "projectManagerId": "usr_003",
            "startDate": "2026-04-01",
            "endDate": "2026-05-01",
            "totalBudget": 500000,
        }
        response = create_project(payload)
        assert response.status_code == 201
        data = response.json()
        iso_date_pattern = r"^\d{4}-\d{2}-\d{2}$"
        assert re.match(iso_date_pattern, data["startDate"])
        assert re.match(iso_date_pattern, data["endDate"])
        client.cookies.clear()

    def test_create_project_timestamps_are_iso_strings(self):
        """Test that timestamps in response are ISO format strings."""
        import re

        login("owner@agency.com")
        payload = {
            "name": "Unique Test Project Timestamps 2026",
            "clientId": "cli_001",
            "projectManagerId": "usr_003",
            "startDate": "2026-04-01",
            "endDate": "2026-05-01",
            "totalBudget": 500000,
        }
        response = create_project(payload)
        assert response.status_code == 201
        data = response.json()
        iso_datetime_pattern = r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}"
        assert re.match(iso_datetime_pattern, data["createdAt"])
        assert re.match(iso_datetime_pattern, data["updatedAt"])
        client.cookies.clear()

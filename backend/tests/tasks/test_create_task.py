"""
Tests for the POST /api/tasks endpoint.

Tests cover:
- Authentication (401 for unauthenticated)
- Role-based access control (403 for team_member, client)
- project_manager restricted to managed projects (403)
- Validation: invalid milestone (400), assignee not in project (400)
- Successful creation by agency_owner, ops_admin, project_manager
- Response structure (201 with task fields)
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


# =========================
# Helper Functions
# =========================

def login(email: str, password: str = "123456"):
    """Login and set cookies on the client instance."""
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, f"Login failed for {email}"


def create_task(payload: dict):
    """Call POST /api/tasks."""
    return client.post("/api/tasks", json=payload)


# Valid payload using known seed data:
# prj_001 / ms_001 / usr_007 (copy@agency.com, team member of prj_001)
VALID_PAYLOAD = {
    "projectId": "prj_001",
    "milestoneId": "ms_001",
    "title": "Test Task Creation",
    "description": "A task created by the test suite",
    "assignedTo": "usr_007",
    "status": "todo",
    "priority": "medium",
    "estimatedHours": 8,
    "dueDate": "2026-06-30",
    "tags": ["test", "automated"],
}


# =====================================================
# AUTHENTICATION TESTS
# =====================================================

class TestAuthentication:
    """Tests for authentication requirements."""

    def test_unauthenticated_request_returns_401(self):
        """Unauthenticated requests must return 401."""
        client.cookies.clear()
        response = create_task(VALID_PAYLOAD)
        assert response.status_code == 401

    def test_authenticated_owner_can_create_task(self):
        """Authenticated agency_owner can create a task."""
        login("owner@agency.com")
        response = create_task(VALID_PAYLOAD)
        assert response.status_code == 201
        client.cookies.clear()


# =====================================================
# ROLE-BASED ACCESS CONTROL TESTS
# =====================================================

class TestRoleBasedAccessControl:
    """Tests for role-based access control."""

    def test_team_member_cannot_create_task(self):
        """team_member must receive 403 when trying to create a task."""
        login("copy@agency.com")
        response = create_task(VALID_PAYLOAD)
        assert response.status_code == 403
        assert "permission" in response.json()["detail"].lower()
        client.cookies.clear()

    def test_client_cannot_create_task(self):
        """client must receive 403 when trying to create a task."""
        login("client@agency.com")
        response = create_task(VALID_PAYLOAD)
        assert response.status_code == 403
        assert "permission" in response.json()["detail"].lower()
        client.cookies.clear()

    def test_ops_admin_can_create_task(self):
        """ops_admin must be able to create a task."""
        login("ops@agency.com")
        response = create_task(VALID_PAYLOAD)
        assert response.status_code == 201
        client.cookies.clear()

    def test_project_manager_can_create_task_in_managed_project(self):
        """project_manager must be able to create a task in their managed project."""
        # usr_003 (pm@agency.com) manages prj_001
        login("pm@agency.com")
        response = create_task(VALID_PAYLOAD)
        assert response.status_code == 201
        client.cookies.clear()

    def test_project_manager_cannot_create_task_in_unmanaged_project(self):
        """project_manager must receive 403 for a project they don't manage."""
        # usr_003 manages prj_001, NOT prj_002
        # prj_002 uses ms_011+ and different team members
        login("pm@agency.com")
        payload = {**VALID_PAYLOAD, "projectId": "prj_002"}
        response = create_task(payload)
        assert response.status_code == 403
        assert "permission" in response.json()["detail"].lower()
        client.cookies.clear()

    def test_project_manager2_can_create_task_in_own_project(self):
        """Second project_manager can create in their own project."""
        # usr_004 (pm2@agency.com) manages prj_002
        # prj_002 milestones: ms_005–ms_008; team members include usr_007, usr_015
        login("pm2@agency.com")
        payload = {
            "projectId": "prj_002",
            "milestoneId": "ms_005",
            "title": "PM2 Test Task",
            "assignedTo": "usr_015",
            "status": "todo",
            "priority": "low",
            "estimatedHours": 4,
            "dueDate": "2026-07-01",
            "tags": [],
        }
        response = create_task(payload)
        assert response.status_code == 201
        client.cookies.clear()


# =====================================================
# VALIDATION TESTS
# =====================================================

class TestValidation:
    """Tests for request validation."""

    def test_nonexistent_project_returns_400(self):
        """A non-existent projectId must return 400."""
        login("owner@agency.com")
        payload = {**VALID_PAYLOAD, "projectId": "prj_nonexistent"}
        response = create_task(payload)
        assert response.status_code == 400
        assert "project" in response.json()["detail"].lower()
        client.cookies.clear()

    def test_milestone_not_in_project_returns_400(self):
        """A milestone from a different project must return 400."""
        login("owner@agency.com")
        # ms_011 belongs to prj_002, not prj_001
        payload = {**VALID_PAYLOAD, "milestoneId": "ms_011"}
        response = create_task(payload)
        assert response.status_code == 400
        assert "milestone" in response.json()["detail"].lower()
        client.cookies.clear()

    def test_nonexistent_milestone_returns_400(self):
        """A non-existent milestoneId must return 400."""
        login("owner@agency.com")
        payload = {**VALID_PAYLOAD, "milestoneId": "ms_nonexistent"}
        response = create_task(payload)
        assert response.status_code == 400
        assert "milestone" in response.json()["detail"].lower()
        client.cookies.clear()

    def test_assignee_not_in_project_returns_400(self):
        """An assignee not in the project team must return 400."""
        login("owner@agency.com")
        # usr_999 does not exist or is not in prj_001's team
        payload = {**VALID_PAYLOAD, "assignedTo": "usr_999"}
        response = create_task(payload)
        assert response.status_code == 400
        assert "team member" in response.json()["detail"].lower()
        client.cookies.clear()

    def test_missing_required_fields_returns_422(self):
        """Missing required fields must return 422."""
        login("owner@agency.com")
        response = client.post("/api/tasks", json={"title": "Missing fields"})
        assert response.status_code == 422
        client.cookies.clear()


# =====================================================
# RESPONSE STRUCTURE TESTS
# =====================================================

class TestResponseStructure:
    """Tests for the 201 response format."""

    def test_response_has_all_required_fields(self):
        """The created task response must include all expected fields."""
        login("owner@agency.com")
        response = create_task(VALID_PAYLOAD)
        assert response.status_code == 201
        data = response.json()
        required = [
            "id", "projectId", "milestoneId", "title", "description",
            "assignedTo", "status", "priority", "estimatedHours",
            "loggedHours", "dueDate", "tags",
        ]
        for field in required:
            assert field in data, f"Missing field: {field}"
        client.cookies.clear()

    def test_response_id_is_tsk_prefixed(self):
        """Created task ID must follow the tsk_NNN format."""
        login("owner@agency.com")
        response = create_task(VALID_PAYLOAD)
        assert response.status_code == 201
        task_id = response.json()["id"]
        assert task_id.startswith("tsk_")
        assert len(task_id.split("_")[1]) >= 3
        client.cookies.clear()

    def test_response_reflects_input_fields(self):
        """Response must echo back the submitted field values."""
        login("owner@agency.com")
        response = create_task(VALID_PAYLOAD)
        assert response.status_code == 201
        data = response.json()
        assert data["projectId"] == VALID_PAYLOAD["projectId"]
        assert data["milestoneId"] == VALID_PAYLOAD["milestoneId"]
        assert data["title"] == VALID_PAYLOAD["title"]
        assert data["description"] == VALID_PAYLOAD["description"]
        assert data["assignedTo"] == VALID_PAYLOAD["assignedTo"]
        assert data["status"] == VALID_PAYLOAD["status"]
        assert data["priority"] == VALID_PAYLOAD["priority"]
        assert data["estimatedHours"] == VALID_PAYLOAD["estimatedHours"]
        assert data["dueDate"] == VALID_PAYLOAD["dueDate"]
        assert set(data["tags"]) == set(VALID_PAYLOAD["tags"])
        client.cookies.clear()

    def test_logged_hours_starts_at_zero(self):
        """New task must have loggedHours = 0."""
        login("owner@agency.com")
        response = create_task(VALID_PAYLOAD)
        assert response.status_code == 201
        assert response.json()["loggedHours"] == 0
        client.cookies.clear()

    def test_optional_fields_default_correctly(self):
        """description and tags are optional; DB NOT NULL fields get safe defaults."""
        login("owner@agency.com")
        # dueDate is required by the DB (NOT NULL); description and tags can be omitted
        payload = {
            "projectId": "prj_001",
            "milestoneId": "ms_001",
            "title": "Minimal Task",
            "assignedTo": "usr_007",
            "status": "todo",
            "priority": "low",
            "dueDate": "2026-12-31",
        }
        response = create_task(payload)
        assert response.status_code == 201
        data = response.json()
        assert data["description"] == ""  # description NOT NULL in DB, empty string stored
        assert data["tags"] == []
        assert data["estimatedHours"] == 0  # estimated_hours NOT NULL in DB, defaults to 0
        assert data["dueDate"] == "2026-12-31"
        client.cookies.clear()

    def test_no_server_error_on_valid_payload(self):
        """Valid creation request must not return a 5xx error."""
        login("owner@agency.com")
        response = create_task(VALID_PAYLOAD)
        assert response.status_code < 500
        client.cookies.clear()

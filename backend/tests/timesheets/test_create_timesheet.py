"""
Tests for POST /api/timesheets.

Tests cover:
- Authentication (401)
- 404 for missing project/task
- Role-based access control
- Validation errors
- Successful creation
"""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def login(email: str, password: str = "123456"):
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, f"Login failed for {email}"


def create_timesheet(data: dict):
    return client.post("/api/timesheets", json=data)


class TestAuthentication:
    def test_unauthenticated_returns_401(self):
        client.cookies.clear()
        response = create_timesheet(
            {
                "projectId": "prj_001",
                "taskId": "tsk_001",
                "date": "2026-01-15",
                "hours": 4,
                "description": "Test entry",
                "billable": True,
            }
        )
        assert response.status_code == 401

    def test_authenticated_returns_not_401(self):
        login("owner@agency.com")
        response = create_timesheet(
            {
                "projectId": "prj_001",
                "taskId": "tsk_001",
                "date": "2026-01-15",
                "hours": 4,
                "description": "Test entry",
                "billable": True,
            }
        )
        assert response.status_code != 401
        client.cookies.clear()


class TestNotFound:
    def test_nonexistent_project_returns_404(self):
        login("owner@agency.com")
        response = create_timesheet(
            {
                "projectId": "prj_nonexistent",
                "taskId": "tsk_001",
                "date": "2026-01-15",
                "hours": 4,
                "description": "Test entry",
                "billable": True,
            }
        )
        assert response.status_code == 404
        assert response.json()["detail"] == "Project not found"
        client.cookies.clear()

    def test_nonexistent_task_returns_404(self):
        login("owner@agency.com")
        response = create_timesheet(
            {
                "projectId": "prj_001",
                "taskId": "tsk_nonexistent",
                "date": "2026-01-15",
                "hours": 4,
                "description": "Test entry",
                "billable": True,
            }
        )
        assert response.status_code == 404
        client.cookies.clear()


class TestRoleBasedAccessControl:
    def test_team_member_can_create_for_own_project(self):
        login("dev@agency.com")
        response = create_timesheet(
            {
                "projectId": "prj_001",
                "taskId": "tsk_001",
                "date": "2026-01-15",
                "hours": 4,
                "description": "Test entry",
                "billable": True,
            }
        )
        assert response.status_code == 200
        client.cookies.clear()

    def test_team_member_cannot_create_for_other_project(self):
        login("dev@agency.com")
        response = create_timesheet(
            {
                "projectId": "prj_002",
                "taskId": "tsk_010",
                "date": "2026-01-15",
                "hours": 4,
                "description": "Test entry",
                "billable": True,
            }
        )
        assert response.status_code == 403
        client.cookies.clear()


class TestValidation:
    def test_hours_must_be_positive(self):
        login("owner@agency.com")
        response = create_timesheet(
            {
                "projectId": "prj_001",
                "taskId": "tsk_001",
                "date": "2026-01-15",
                "hours": 0,
                "description": "Test entry",
                "billable": True,
            }
        )
        assert response.status_code == 400
        client.cookies.clear()


class TestResponseStructure:
    def test_response_has_required_fields(self):
        login("owner@agency.com")
        response = create_timesheet(
            {
                "projectId": "prj_001",
                "taskId": "tsk_001",
                "date": "2026-01-15",
                "hours": 4,
                "description": "Test entry",
                "billable": True,
            }
        )
        assert response.status_code == 200
        data = response.json()
        for field in (
            "id",
            "userId",
            "taskId",
            "projectId",
            "date",
            "hours",
            "description",
            "billable",
            "status",
        ):
            assert field in data, f"Missing field: {field}"
        client.cookies.clear()

    def test_created_timesheet_has_draft_status(self):
        login("owner@agency.com")
        response = create_timesheet(
            {
                "projectId": "prj_001",
                "taskId": "tsk_001",
                "date": "2026-01-15",
                "hours": 4,
                "description": "Test entry",
                "billable": True,
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "draft"
        client.cookies.clear()

    def test_timesheet_id_starts_with_tse(self):
        login("owner@agency.com")
        response = create_timesheet(
            {
                "projectId": "prj_001",
                "taskId": "tsk_001",
                "date": "2026-01-15",
                "hours": 4,
                "description": "Test entry",
                "billable": True,
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert data["id"].startswith("tse_")
        client.cookies.clear()

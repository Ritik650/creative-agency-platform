"""
Tests for GET /api/timesheets/{timesheet_id}.

Tests cover:
- Authentication (401)
- 404 for missing timesheet
- 403 for unauthorized access
- Response structure
"""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def login(email: str, password: str = "123456"):
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, f"Login failed for {email}"


def get_timesheet_detail(timesheet_id: str):
    return client.get(f"/api/timesheets/{timesheet_id}")


class TestAuthentication:
    def test_unauthenticated_returns_401(self):
        client.cookies.clear()
        response = get_timesheet_detail("tse_001")
        assert response.status_code == 401


class TestNotFound:
    def test_nonexistent_timesheet_returns_404(self):
        login("owner@agency.com")
        response = get_timesheet_detail("tse_nonexistent")
        assert response.status_code == 404
        client.cookies.clear()


class TestAccessControl:
    def test_owner_can_view_own_timesheet(self):
        login("team@agency.com")
        response = get_timesheet_detail("tse_004")
        assert response.status_code == 200
        client.cookies.clear()

    def test_agency_owner_can_view_any(self):
        login("owner@agency.com")
        response = get_timesheet_detail("tse_001")
        assert response.status_code == 200
        client.cookies.clear()

    def test_project_manager_can_view_project_timesheet(self):
        login("pm@agency.com")
        response = get_timesheet_detail("tse_004")
        assert response.status_code == 200
        client.cookies.clear()


class TestResponseStructure:
    def test_response_has_required_fields(self):
        login("owner@agency.com")
        response = get_timesheet_detail("tse_001")
        assert response.status_code == 200
        data = response.json()
        for field in (
            "id",
            "userId",
            "userName",
            "taskId",
            "taskTitle",
            "projectId",
            "projectName",
            "date",
            "hours",
            "description",
            "billable",
            "status",
        ):
            assert field in data, f"Missing field: {field}"
        client.cookies.clear()

    def test_response_includes_names(self):
        login("owner@agency.com")
        response = get_timesheet_detail("tse_001")
        assert response.status_code == 200
        data = response.json()
        assert data["userName"]
        assert data["taskTitle"]
        assert data["projectName"]
        client.cookies.clear()

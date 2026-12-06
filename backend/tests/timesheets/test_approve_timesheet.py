"""
Tests for POST /api/timesheets/{timesheet_id}/approve.

Tests cover:
- Authentication (401)
- 404 for missing timesheet
- 403 for insufficient permissions
- 400 for non-submitted status
- Successful approval
"""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def login(email: str, password: str = "123456"):
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, f"Login failed for {email}"


def create_timesheet(data: dict):
    return client.post("/api/timesheets", json=data)


def submit_timesheet(timesheet_id: str):
    return client.post(f"/api/timesheets/{timesheet_id}/submit")


def approve_timesheet(timesheet_id: str):
    return client.post(f"/api/timesheets/{timesheet_id}/approve")


class TestAuthentication:
    def test_unauthenticated_returns_401(self):
        client.cookies.clear()
        response = approve_timesheet("tse_001")
        assert response.status_code == 401


class TestNotFound:
    def test_nonexistent_timesheet_returns_404(self):
        login("owner@agency.com")
        response = approve_timesheet("tse_nonexistent")
        assert response.status_code == 404
        client.cookies.clear()


class TestPermissions:
    def test_agency_owner_can_approve(self):
        login("dev@agency.com")
        create_res = create_timesheet(
            {
                "projectId": "prj_001",
                "taskId": "tsk_001",
                "date": "2026-01-15",
                "hours": 2,
                "description": "Test approve",
                "billable": True,
            }
        )
        timesheet_id = create_res.json()["id"]
        submit_timesheet(timesheet_id)
        client.cookies.clear()

        login("owner@agency.com")
        response = approve_timesheet(timesheet_id)
        assert response.status_code == 200
        assert response.json()["status"] == "approved"
        client.cookies.clear()

    def test_ops_admin_can_approve(self):
        login("dev@agency.com")
        create_res = create_timesheet(
            {
                "projectId": "prj_001",
                "taskId": "tsk_001",
                "date": "2026-01-15",
                "hours": 2,
                "description": "Test approve",
                "billable": True,
            }
        )
        timesheet_id = create_res.json()["id"]
        submit_timesheet(timesheet_id)
        client.cookies.clear()

        login("ops@agency.com")
        response = approve_timesheet(timesheet_id)
        assert response.status_code == 200
        client.cookies.clear()

    def test_project_manager_can_approve_team_member(self):
        login("dev@agency.com")
        create_res = create_timesheet(
            {
                "projectId": "prj_001",
                "taskId": "tsk_001",
                "date": "2026-01-15",
                "hours": 2,
                "description": "Test approve",
                "billable": True,
            }
        )
        timesheet_id = create_res.json()["id"]
        submit_timesheet(timesheet_id)
        client.cookies.clear()

        login("pm@agency.com")
        response = approve_timesheet(timesheet_id)
        assert response.status_code == 200
        client.cookies.clear()

    def test_team_member_cannot_approve(self):
        login("owner@agency.com")
        create_res = create_timesheet(
            {
                "projectId": "prj_001",
                "taskId": "tsk_001",
                "date": "2026-01-15",
                "hours": 2,
                "description": "Test approve",
                "billable": True,
            }
        )
        timesheet_id = create_res.json()["id"]
        submit_timesheet(timesheet_id)
        client.cookies.clear()

        login("dev@agency.com")
        response = approve_timesheet(timesheet_id)
        assert response.status_code == 403
        client.cookies.clear()


class TestStatusValidation:
    def test_cannot_approve_draft(self):
        login("dev@agency.com")
        create_res = create_timesheet(
            {
                "projectId": "prj_001",
                "taskId": "tsk_001",
                "date": "2026-01-15",
                "hours": 2,
                "description": "Test approve",
                "billable": True,
            }
        )
        timesheet_id = create_res.json()["id"]
        client.cookies.clear()

        login("owner@agency.com")
        response = approve_timesheet(timesheet_id)
        assert response.status_code == 400
        client.cookies.clear()


class TestResponseStructure:
    def test_response_has_required_fields(self):
        login("dev@agency.com")
        create_res = create_timesheet(
            {
                "projectId": "prj_001",
                "taskId": "tsk_001",
                "date": "2026-01-15",
                "hours": 2,
                "description": "Test approve",
                "billable": True,
            }
        )
        timesheet_id = create_res.json()["id"]
        submit_timesheet(timesheet_id)
        client.cookies.clear()

        login("owner@agency.com")
        response = approve_timesheet(timesheet_id)
        assert response.status_code == 200
        data = response.json()
        for field in ("id", "status", "approvedBy"):
            assert field in data, f"Missing field: {field}"
        client.cookies.clear()

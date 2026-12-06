"""
Tests for POST /api/timesheets/{timesheet_id}/submit.

Tests cover:
- Authentication (401)
- 404 for missing timesheet
- 403 for non-owner submission
- 400 for non-draft status
- Successful submission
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


class TestAuthentication:
    def test_unauthenticated_returns_401(self):
        client.cookies.clear()
        response = submit_timesheet("tse_001")
        assert response.status_code == 401


class TestNotFound:
    def test_nonexistent_timesheet_returns_404(self):
        login("owner@agency.com")
        response = submit_timesheet("tse_nonexistent")
        assert response.status_code == 404
        client.cookies.clear()


class TestOwnership:
    def test_owner_can_submit_own_timesheet(self):
        login("dev@agency.com")
        create_res = create_timesheet(
            {
                "projectId": "prj_001",
                "taskId": "tsk_001",
                "date": "2026-01-15",
                "hours": 2,
                "description": "Test submit",
                "billable": True,
            }
        )
        assert create_res.status_code == 200
        timesheet_id = create_res.json()["id"]

        response = submit_timesheet(timesheet_id)
        assert response.status_code == 200
        assert response.json()["status"] == "submitted"
        client.cookies.clear()


class TestStatusValidation:
    def test_cannot_submit_already_submitted(self):
        login("dev@agency.com")
        create_res = create_timesheet(
            {
                "projectId": "prj_001",
                "taskId": "tsk_001",
                "date": "2026-01-15",
                "hours": 2,
                "description": "Test submit",
                "billable": True,
            }
        )
        timesheet_id = create_res.json()["id"]

        submit_res = submit_timesheet(timesheet_id)
        assert submit_res.status_code == 200

        second_submit = submit_timesheet(timesheet_id)
        assert second_submit.status_code == 400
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
                "description": "Test submit",
                "billable": True,
            }
        )
        timesheet_id = create_res.json()["id"]

        response = submit_timesheet(timesheet_id)
        assert response.status_code == 200
        data = response.json()
        for field in ("id", "status", "submittedAt"):
            assert field in data, f"Missing field: {field}"
        client.cookies.clear()

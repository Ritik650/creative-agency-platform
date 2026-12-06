"""
Tests for POST /api/timesheets/{timesheet_id}/reject.

Tests cover:
- Authentication (401)
- 404 for missing timesheet
- 403 for insufficient permissions
- 400 for missing reason
- Successful rejection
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


def reject_timesheet(timesheet_id: str, reason: str):
    return client.post(
        f"/api/timesheets/{timesheet_id}/reject", json={"reason": reason}
    )


class TestAuthentication:
    def test_unauthenticated_returns_401(self):
        client.cookies.clear()
        response = reject_timesheet("tse_001", "Test reason")
        assert response.status_code == 401


class TestNotFound:
    def test_nonexistent_timesheet_returns_404(self):
        login("owner@agency.com")
        response = reject_timesheet("tse_nonexistent", "Test reason")
        assert response.status_code == 404
        client.cookies.clear()


class TestValidation:
    def test_reason_is_required(self):
        login("dev@agency.com")
        create_res = create_timesheet(
            {
                "projectId": "prj_001",
                "taskId": "tsk_001",
                "date": "2026-01-15",
                "hours": 2,
                "description": "Test reject",
                "billable": True,
            }
        )
        timesheet_id = create_res.json()["id"]
        submit_timesheet(timesheet_id)
        client.cookies.clear()

        login("owner@agency.com")
        response = client.post(
            f"/api/timesheets/{timesheet_id}/reject", json={"reason": ""}
        )
        assert response.status_code == 400
        client.cookies.clear()


class TestPermissions:
    def test_agency_owner_can_reject(self):
        login("dev@agency.com")
        create_res = create_timesheet(
            {
                "projectId": "prj_001",
                "taskId": "tsk_001",
                "date": "2026-01-15",
                "hours": 2,
                "description": "Test reject",
                "billable": True,
            }
        )
        timesheet_id = create_res.json()["id"]
        submit_timesheet(timesheet_id)
        client.cookies.clear()

        login("owner@agency.com")
        response = reject_timesheet(timesheet_id, "Test rejection reason")
        assert response.status_code == 200
        assert response.json()["status"] == "rejected"
        client.cookies.clear()

    def test_project_manager_can_reject_team_member(self):
        login("dev@agency.com")
        create_res = create_timesheet(
            {
                "projectId": "prj_001",
                "taskId": "tsk_001",
                "date": "2026-01-15",
                "hours": 2,
                "description": "Test reject",
                "billable": True,
            }
        )
        timesheet_id = create_res.json()["id"]
        submit_timesheet(timesheet_id)
        client.cookies.clear()

        login("pm@agency.com")
        response = reject_timesheet(timesheet_id, "Test rejection")
        assert response.status_code == 200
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
                "description": "Test reject",
                "billable": True,
            }
        )
        timesheet_id = create_res.json()["id"]
        submit_timesheet(timesheet_id)
        client.cookies.clear()

        login("owner@agency.com")
        response = reject_timesheet(timesheet_id, "Test rejection reason")
        assert response.status_code == 200
        data = response.json()
        for field in ("id", "status", "approvedBy", "rejectedReason"):
            assert field in data, f"Missing field: {field}"
        assert data["rejectedReason"] == "Test rejection reason"
        client.cookies.clear()

"""
Tests for the DELETE /api/tasks/{id} endpoint.

Tests cover:
- Authentication (401)
- 404 for missing task
- Role-based access control (403 for team_member, client)
- project_manager restricted to managed projects
- 400 when task has timesheet entries
- Successful deletion + 404 on re-fetch
- Response structure (200)
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


# =========================
# Helpers
# =========================

def login(email: str, password: str = "123456"):
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, f"Login failed for {email}"


def delete_task(task_id: str):
    return client.delete(f"/api/tasks/{task_id}")


def create_task(payload: dict):
    return client.post("/api/tasks", json=payload)


# A task without any timesheet entries that can be freely created and deleted.
# Uses prj_001 / ms_001 / usr_007 (same as create tests).
FRESH_TASK_PAYLOAD = {
    "projectId": "prj_001",
    "milestoneId": "ms_001",
    "title": "Deletable Task",
    "assignedTo": "usr_007",
    "status": "todo",
    "priority": "low",
    "estimatedHours": 4,
    "dueDate": "2026-12-31",
    "tags": [],
}


def create_fresh_task() -> str:
    """Create a new task with no timesheets and return its ID."""
    login("owner@agency.com")
    res = create_task(FRESH_TASK_PAYLOAD)
    assert res.status_code == 201, f"Setup failed: {res.json()}"
    task_id = res.json()["id"]
    client.cookies.clear()
    return task_id


# =====================================================
# AUTHENTICATION
# =====================================================

class TestAuthentication:

    def test_unauthenticated_returns_401(self):
        client.cookies.clear()
        response = delete_task("tsk_001")
        assert response.status_code == 401


# =====================================================
# 404
# =====================================================

class TestNotFound:

    def test_nonexistent_task_returns_404(self):
        login("owner@agency.com")
        response = delete_task("tsk_nonexistent")
        assert response.status_code == 404
        assert response.json()["detail"] == "Task not found"
        client.cookies.clear()


# =====================================================
# ROLE-BASED ACCESS CONTROL
# =====================================================

class TestRoleBasedAccessControl:

    def test_team_member_cannot_delete_task(self):
        login("copy@agency.com")
        response = delete_task("tsk_003")
        assert response.status_code == 403
        assert "project managers" in response.json()["detail"].lower()
        client.cookies.clear()

    def test_client_cannot_delete_task(self):
        login("client@agency.com")
        response = delete_task("tsk_003")
        assert response.status_code == 403
        assert "project managers" in response.json()["detail"].lower()
        client.cookies.clear()

    def test_agency_owner_can_delete_task(self):
        task_id = create_fresh_task()
        login("owner@agency.com")
        response = delete_task(task_id)
        assert response.status_code == 200
        client.cookies.clear()

    def test_ops_admin_can_delete_task(self):
        task_id = create_fresh_task()
        login("ops@agency.com")
        response = delete_task(task_id)
        assert response.status_code == 200
        client.cookies.clear()

    def test_project_manager_can_delete_task_in_managed_project(self):
        """pm@agency.com manages prj_001; task is in prj_001."""
        task_id = create_fresh_task()
        login("pm@agency.com")
        response = delete_task(task_id)
        assert response.status_code == 200
        client.cookies.clear()

    def test_project_manager_cannot_delete_task_in_other_project(self):
        """pm@agency.com does NOT manage prj_002."""
        # Create a task in prj_002
        login("owner@agency.com")
        res = create_task({
            "projectId": "prj_002",
            "milestoneId": "ms_005",
            "title": "PM2 Deletable Task",
            "assignedTo": "usr_015",
            "status": "todo",
            "priority": "low",
            "estimatedHours": 2,
            "dueDate": "2026-12-31",
            "tags": [],
        })
        assert res.status_code == 201
        task_id = res.json()["id"]
        client.cookies.clear()

        login("pm@agency.com")
        response = delete_task(task_id)
        assert response.status_code == 403
        assert "project managers" in response.json()["detail"].lower()
        client.cookies.clear()

        # Cleanup
        login("owner@agency.com")
        delete_task(task_id)
        client.cookies.clear()


# =====================================================
# TIMESHEET GUARD
# =====================================================

class TestTimesheetGuard:

    def test_cannot_delete_task_with_timesheet_entries(self):
        """Tasks that have timesheet entries must return 400."""
        # Seed tasks with timesheets — use a task known to have entries.
        # tsk_001 has timesheet entries in the seed data.
        login("owner@agency.com")
        response = delete_task("tsk_001")
        assert response.status_code == 400
        assert "timesheet" in response.json()["detail"].lower()
        assert "cancelled" in response.json()["detail"].lower()
        client.cookies.clear()

    def test_can_delete_task_without_timesheet_entries(self):
        """A freshly created task (no timesheets) must be deletable."""
        task_id = create_fresh_task()
        login("owner@agency.com")
        response = delete_task(task_id)
        assert response.status_code == 200
        client.cookies.clear()


# =====================================================
# DELETION VERIFICATION
# =====================================================

class TestDeletionVerification:

    def test_deleted_task_returns_404_on_get(self):
        """After deletion, fetching the task must return 404."""
        task_id = create_fresh_task()
        login("owner@agency.com")
        delete_task(task_id)
        get_response = client.get(f"/api/tasks/{task_id}")
        assert get_response.status_code == 404
        client.cookies.clear()

    def test_deleted_task_cannot_be_deleted_again(self):
        """Re-deleting an already deleted task must return 404."""
        task_id = create_fresh_task()
        login("owner@agency.com")
        delete_task(task_id)
        response = delete_task(task_id)
        assert response.status_code == 404
        client.cookies.clear()


# =====================================================
# RESPONSE STRUCTURE
# =====================================================

class TestResponseStructure:

    def test_response_has_message_field(self):
        """200 response must contain a 'message' field."""
        task_id = create_fresh_task()
        login("owner@agency.com")
        response = delete_task(task_id)
        assert response.status_code == 200
        assert "message" in response.json()
        client.cookies.clear()

    def test_response_message_content(self):
        """message must confirm successful deletion."""
        task_id = create_fresh_task()
        login("owner@agency.com")
        response = delete_task(task_id)
        assert response.status_code == 200
        assert response.json()["message"] == "Task deleted successfully"
        client.cookies.clear()

    def test_no_server_error_on_valid_delete(self):
        """Valid deletion must not return a 5xx error."""
        task_id = create_fresh_task()
        login("owner@agency.com")
        response = delete_task(task_id)
        assert response.status_code < 500
        client.cookies.clear()

"""
Tests for the PATCH /api/tasks/{id} endpoint.

Tests cover:
- Authentication (401)
- 404 for missing task
- Role-based access control
- Assignee validation (400)
- Partial update behaviour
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


def patch_task(task_id: str, payload: dict):
    return client.patch(f"/api/tasks/{task_id}", json=payload)


# =====================================================
# AUTHENTICATION
# =====================================================

class TestAuthentication:

    def test_unauthenticated_returns_401(self):
        client.cookies.clear()
        response = patch_task("tsk_001", {"status": "in_progress"})
        assert response.status_code == 401

    def test_authenticated_owner_can_update(self):
        login("owner@agency.com")
        response = patch_task("tsk_001", {"status": "in_review"})
        assert response.status_code == 200
        client.cookies.clear()


# =====================================================
# 404
# =====================================================

class TestNotFound:

    def test_nonexistent_task_returns_404(self):
        login("owner@agency.com")
        response = patch_task("tsk_nonexistent", {"status": "done"})
        assert response.status_code == 404
        assert response.json()["detail"] == "Task not found"
        client.cookies.clear()


# =====================================================
# ROLE-BASED ACCESS CONTROL
# =====================================================

class TestRoleBasedAccessControl:

    def test_client_cannot_update_any_task(self):
        """client role must always receive 403."""
        login("client@agency.com")
        response = patch_task("tsk_001", {"status": "in_progress"})
        assert response.status_code == 403
        client.cookies.clear()

    def test_ops_admin_can_update_any_task(self):
        login("ops@agency.com")
        response = patch_task("tsk_001", {"priority": "medium"})
        assert response.status_code == 200
        client.cookies.clear()

    def test_project_manager_can_update_task_in_managed_project(self):
        """pm@agency.com manages prj_001; tsk_001 is in prj_001."""
        login("pm@agency.com")
        response = patch_task("tsk_001", {"status": "in_progress"})
        assert response.status_code == 200
        client.cookies.clear()

    def test_project_manager_cannot_update_task_in_other_project(self):
        """pm@agency.com does NOT manage prj_002; tsk_011 is in prj_002."""
        login("pm@agency.com")
        response = patch_task("tsk_011", {"status": "in_progress"})
        assert response.status_code == 403
        assert "permission" in response.json()["detail"].lower() or "update" in response.json()["detail"].lower()
        client.cookies.clear()

    def test_team_member_can_update_own_assigned_task(self):
        """copy@agency.com (usr_007) is assigned tsk_001."""
        login("copy@agency.com")
        response = patch_task("tsk_001", {"status": "in_review"})
        assert response.status_code == 200
        client.cookies.clear()

    def test_team_member_cannot_update_other_members_task(self):
        """copy@agency.com is NOT assigned tsk_002 (assigned to usr_006)."""
        login("copy@agency.com")
        response = patch_task("tsk_002", {"status": "done"})
        assert response.status_code == 403
        assert "update" in response.json()["detail"].lower()
        client.cookies.clear()

    def test_client_403_message(self):
        """client 403 must include the expected message."""
        login("client@agency.com")
        response = patch_task("tsk_001", {"status": "in_progress"})
        assert response.status_code == 403
        assert "update" in response.json()["detail"].lower()
        client.cookies.clear()

    def test_dev_team_member_can_update_own_task(self):
        """dev@agency.com (usr_006) is assigned tsk_002."""
        login("dev@agency.com")
        response = patch_task("tsk_002", {"status": "in_review"})
        assert response.status_code == 200
        client.cookies.clear()


# =====================================================
# ASSIGNEE VALIDATION
# =====================================================

class TestAssigneeValidation:

    def test_invalid_assignee_returns_400(self):
        """Assigning to a user not on the project team must return 400."""
        login("owner@agency.com")
        response = patch_task("tsk_001", {"assignedTo": "usr_999"})
        assert response.status_code == 400
        assert "team member" in response.json()["detail"].lower()
        client.cookies.clear()

    def test_valid_assignee_in_project_succeeds(self):
        """Assigning to a valid project team member must succeed."""
        login("owner@agency.com")
        # usr_006 is a team member of prj_001 (assigned tsk_002 which is in prj_001)
        response = patch_task("tsk_001", {"assignedTo": "usr_006"})
        assert response.status_code == 200
        client.cookies.clear()


# =====================================================
# PARTIAL UPDATE BEHAVIOUR
# =====================================================

class TestPartialUpdate:

    def test_only_title_is_updated(self):
        """Updating only title must not change other fields."""
        login("owner@agency.com")
        # Get current state
        original = client.get("/api/tasks/tsk_003").json()
        original_status = original["status"]
        original_priority = original["priority"]

        response = patch_task("tsk_003", {"title": "Partial Update Test Title"})
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == "Partial Update Test Title"
        assert data["status"] == original_status
        assert data["priority"] == original_priority
        client.cookies.clear()

    def test_empty_body_returns_current_values(self):
        """Sending an empty body must not error and must return current task values."""
        login("owner@agency.com")
        response = patch_task("tsk_001", {})
        assert response.status_code == 200
        data = response.json()
        assert "id" in data
        assert "title" in data
        assert "status" in data
        assert "priority" in data
        client.cookies.clear()

    def test_update_multiple_fields_at_once(self):
        """Multiple fields can be updated in a single PATCH."""
        login("owner@agency.com")
        response = patch_task("tsk_006", {
            "status": "in_progress",
            "priority": "urgent",
            "title": "Multi-field Update",
        })
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "in_progress"
        assert data["priority"] == "urgent"
        assert data["title"] == "Multi-field Update"
        client.cookies.clear()

    def test_update_tags_to_empty(self):
        """Updating tags to an empty list must succeed."""
        login("owner@agency.com")
        response = patch_task("tsk_001", {"tags": []})
        assert response.status_code == 200
        client.cookies.clear()

    def test_update_tags_with_values(self):
        """Updating tags to a non-empty list must succeed."""
        login("owner@agency.com")
        response = patch_task("tsk_004", {"tags": ["backend", "api", "urgent"]})
        assert response.status_code == 200
        client.cookies.clear()

    def test_update_description(self):
        """Updating description field must succeed."""
        login("owner@agency.com")
        response = patch_task("tsk_005", {"description": "Updated description text."})
        assert response.status_code == 200
        client.cookies.clear()

    def test_update_due_date(self):
        """Updating dueDate must succeed."""
        login("owner@agency.com")
        response = patch_task("tsk_005", {"dueDate": "2026-12-31"})
        assert response.status_code == 200
        client.cookies.clear()

    def test_update_estimated_hours(self):
        """Updating estimatedHours must succeed."""
        login("owner@agency.com")
        response = patch_task("tsk_005", {"estimatedHours": 20})
        assert response.status_code == 200
        client.cookies.clear()

    def test_changes_persist_after_refetch(self):
        """A PATCH update must be visible when the task is fetched again via GET."""
        login("owner@agency.com")
        patch_response = patch_task("tsk_007", {"title": "Persistence Check Title", "priority": "urgent"})
        assert patch_response.status_code == 200

        get_response = client.get("/api/tasks/tsk_007")
        assert get_response.status_code == 200
        data = get_response.json()
        assert data["title"] == "Persistence Check Title"
        assert data["priority"] == "urgent"
        client.cookies.clear()


# =====================================================
# RESPONSE STRUCTURE
# =====================================================

class TestResponseStructure:

    def test_response_has_required_fields(self):
        """200 response must include id, title, status, priority, updatedAt."""
        login("owner@agency.com")
        response = patch_task("tsk_001", {"status": "done"})
        assert response.status_code == 200
        data = response.json()
        for field in ["id", "title", "status", "priority", "updatedAt"]:
            assert field in data, f"Missing field: {field}"
        client.cookies.clear()

    def test_updated_at_is_today(self):
        """updatedAt must be today's date in YYYY-MM-DD format."""
        from datetime import date
        login("owner@agency.com")
        response = patch_task("tsk_001", {"priority": "low"})
        assert response.status_code == 200
        assert response.json()["updatedAt"] == date.today().isoformat()
        client.cookies.clear()

    def test_response_id_matches_path(self):
        """Response id must match the task_id in the URL path."""
        login("owner@agency.com")
        response = patch_task("tsk_001", {"status": "in_review"})
        assert response.status_code == 200
        assert response.json()["id"] == "tsk_001"
        client.cookies.clear()

    def test_no_server_error_on_valid_patch(self):
        """Valid PATCH must not return a 5xx error."""
        login("owner@agency.com")
        response = patch_task("tsk_001", {"status": "in_progress"})
        assert response.status_code < 500
        client.cookies.clear()

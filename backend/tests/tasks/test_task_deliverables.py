"""
Tests for GET /api/tasks/{task_id}/deliverables

Tests cover:
- Authentication (401)
- Role-based access control (200 / 403)
- 404 for missing tasks
- Response structure with nested versions
- Seed data verification
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def login(email: str, password: str = "123456"):
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, f"Login failed for {email}"


def get_task_deliverables(task_id: str):
    return client.get(f"/api/tasks/{task_id}/deliverables")


class TestAuthentication:
    def test_unauthenticated_returns_401(self):
        client.cookies.clear()
        response = get_task_deliverables("tsk_003")
        assert response.status_code == 401

    def test_authenticated_returns_200(self):
        login("owner@agency.com")
        response = get_task_deliverables("tsk_003")
        assert response.status_code == 200
        client.cookies.clear()


class TestNotFound:
    def test_nonexistent_task_returns_404(self):
        login("owner@agency.com")
        response = get_task_deliverables("tsk_nonexistent")
        assert response.status_code == 404
        assert response.json()["detail"] == "Task not found"
        client.cookies.clear()


class TestRoleBasedAccessControl:
    def test_agency_owner_can_access_any_task(self):
        login("owner@agency.com")
        for task_id in ["tsk_003", "tsk_004", "tsk_009"]:
            response = get_task_deliverables(task_id)
            assert response.status_code == 200, f"Failed for {task_id}"
        client.cookies.clear()

    def test_ops_admin_can_access_any_task(self):
        login("ops@agency.com")
        for task_id in ["tsk_003", "tsk_009"]:
            response = get_task_deliverables(task_id)
            assert response.status_code == 200, f"Failed for {task_id}"
        client.cookies.clear()

    def test_project_manager_can_access_task_in_managed_project(self):
        login("pm@agency.com")
        response = get_task_deliverables("tsk_003")
        assert response.status_code == 200
        client.cookies.clear()

    def test_project_manager_cannot_access_task_in_other_project(self):
        login("pm@agency.com")
        response = get_task_deliverables("tsk_011")
        assert response.status_code == 403
        client.cookies.clear()

    def test_project_manager2_can_access_own_project_task(self):
        login("pm2@agency.com")
        response = get_task_deliverables("tsk_011")
        assert response.status_code == 200
        client.cookies.clear()

    def test_project_manager2_cannot_access_other_project_task(self):
        login("pm2@agency.com")
        response = get_task_deliverables("tsk_003")
        assert response.status_code == 403
        client.cookies.clear()

    def test_team_member_can_access_own_assigned_task(self):
        login("riya@agency.com")
        response = get_task_deliverables("tsk_003")
        assert response.status_code == 200
        client.cookies.clear()

    def test_team_member_cannot_access_other_members_task(self):
        login("copy@agency.com")
        response = get_task_deliverables("tsk_003")
        assert response.status_code == 403
        client.cookies.clear()

    def test_client_can_access_task_in_own_project(self):
        login("client@agency.com")
        response = get_task_deliverables("tsk_003")
        assert response.status_code == 200
        client.cookies.clear()

    def test_client_cannot_access_task_in_other_project(self):
        login("client@agency.com")
        response = get_task_deliverables("tsk_011")
        assert response.status_code == 403
        client.cookies.clear()


class TestResponseStructure:
    def test_response_has_deliverables_key(self):
        login("owner@agency.com")
        data = get_task_deliverables("tsk_003").json()
        assert "deliverables" in data
        assert isinstance(data["deliverables"], list)
        client.cookies.clear()

    def test_deliverable_item_has_required_fields(self):
        login("owner@agency.com")
        data = get_task_deliverables("tsk_003").json()
        if len(data["deliverables"]) > 0:
            dlv = data["deliverables"][0]
            for field in (
                "id",
                "projectId",
                "milestoneId",
                "milestoneTitle",
                "title",
                "description",
                "assignedTo",
                "assignedToName",
                "status",
                "currentVersion",
                "versions",
            ):
                assert field in dlv, f"Missing field: {field}"
        client.cookies.clear()

    def test_version_item_has_required_fields(self):
        login("owner@agency.com")
        data = get_task_deliverables("tsk_003").json()
        if (
            len(data["deliverables"]) > 0
            and len(data["deliverables"][0]["versions"]) > 0
        ):
            ver = data["deliverables"][0]["versions"][0]
            for field in (
                "id",
                "deliverableId",
                "version",
                "uploadedBy",
                "uploadedByName",
                "uploadedAt",
                "note",
                "fileUrl",
                "agencyApprovalStatus",
                "clientApprovalStatus",
            ):
                assert field in ver, f"Missing version field: {field}"
        client.cookies.clear()

    def test_user_names_are_resolved(self):
        login("owner@agency.com")
        data = get_task_deliverables("tsk_003").json()
        for dlv in data["deliverables"]:
            assert isinstance(dlv["assignedToName"], str)
            assert len(dlv["assignedToName"]) > 0
            for ver in dlv["versions"]:
                assert isinstance(ver["uploadedByName"], str)
                assert len(ver["uploadedByName"]) > 0
        client.cookies.clear()

    def test_no_server_error_on_valid_request(self):
        login("owner@agency.com")
        assert get_task_deliverables("tsk_003").status_code < 500
        client.cookies.clear()


class TestSeedData:
    def test_tsk_003_has_deliverable(self):
        """tsk_003 has dlv_001 (Dashboard Wireframes)."""
        login("owner@agency.com")
        data = get_task_deliverables("tsk_003").json()
        dlv_ids = [d["id"] for d in data["deliverables"]]
        assert "dlv_001" in dlv_ids
        client.cookies.clear()

    def test_dlv_001_details(self):
        """dlv_001 has correct details."""
        login("owner@agency.com")
        data = get_task_deliverables("tsk_003").json()
        dlv_001 = next((d for d in data["deliverables"] if d["id"] == "dlv_001"), None)
        assert dlv_001 is not None
        assert dlv_001["title"] == "Dashboard Wireframes"
        assert dlv_001["status"] == "approved"
        assert dlv_001["assignedToName"] == "Riya Malhotra"
        client.cookies.clear()

    def test_dlv_001_has_versions(self):
        """dlv_001 has 2 versions."""
        login("owner@agency.com")
        data = get_task_deliverables("tsk_003").json()
        dlv_001 = next((d for d in data["deliverables"] if d["id"] == "dlv_001"), None)
        assert dlv_001 is not None
        assert len(dlv_001["versions"]) == 2
        client.cookies.clear()

    def test_tsk_004_has_deliverable(self):
        """tsk_004 has dlv_002 (Dashboard High-Fidelity Mockups)."""
        login("owner@agency.com")
        data = get_task_deliverables("tsk_004").json()
        dlv_ids = [d["id"] for d in data["deliverables"]]
        assert "dlv_002" in dlv_ids
        client.cookies.clear()

    def test_tsk_009_has_deliverable(self):
        """tsk_009 has dlv_003 (Interactive Prototype)."""
        login("owner@agency.com")
        data = get_task_deliverables("tsk_009").json()
        dlv_ids = [d["id"] for d in data["deliverables"]]
        assert "dlv_003" in dlv_ids
        client.cookies.clear()

    def test_task_without_deliverables_returns_empty_list(self):
        """Task with no deliverables returns empty list."""
        login("owner@agency.com")
        data = get_task_deliverables("tsk_001").json()
        assert data["deliverables"] == []
        client.cookies.clear()

    def test_milestone_title_is_resolved(self):
        """Milestone title should be resolved."""
        login("owner@agency.com")
        data = get_task_deliverables("tsk_003").json()
        dlv_001 = next((d for d in data["deliverables"] if d["id"] == "dlv_001"), None)
        assert dlv_001 is not None
        assert dlv_001["milestoneTitle"] == "Design & Prototyping"
        client.cookies.clear()

    def test_version_approval_status(self):
        """Version approval statuses are present."""
        login("owner@agency.com")
        data = get_task_deliverables("tsk_003").json()
        dlv_001 = next((d for d in data["deliverables"] if d["id"] == "dlv_001"), None)
        assert dlv_001 is not None
        for ver in dlv_001["versions"]:
            assert ver["agencyApprovalStatus"] in ("pending", "approved")
            assert ver["clientApprovalStatus"] in ("pending", "approved")
        client.cookies.clear()

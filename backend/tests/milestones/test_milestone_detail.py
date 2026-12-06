"""
Tests for GET /api/milestones/{milestone_id}.

Tests cover:
- Authentication (401)
- 404 for missing milestone
- Role-based access control
- Response structure
- Task data accuracy
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def login(email: str, password: str = "123456"):
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, f"Login failed for {email}"


def get_milestone_detail(milestone_id: str):
    return client.get(f"/api/milestones/{milestone_id}")


class TestAuthentication:
    def test_unauthenticated_returns_401(self):
        client.cookies.clear()
        response = get_milestone_detail("ms_001")
        assert response.status_code == 401

    def test_authenticated_returns_200(self, db_session):
        login("owner@agency.com")
        response = get_milestone_detail("ms_001")
        assert response.status_code == 200
        client.cookies.clear()


class TestNotFound:
    def test_nonexistent_milestone_returns_404(self, db_session):
        login("owner@agency.com")
        response = get_milestone_detail("ms_nonexistent")
        assert response.status_code == 404
        assert response.json()["detail"] == "Milestone not found"
        client.cookies.clear()


class TestRoleBasedAccessControl:
    def test_agency_owner_can_access_any_milestone(self, db_session):
        login("owner@agency.com")
        assert get_milestone_detail("ms_001").status_code == 200
        assert get_milestone_detail("ms_005").status_code == 200
        client.cookies.clear()

    def test_ops_admin_can_access_any_milestone(self, db_session):
        login("ops@agency.com")
        assert get_milestone_detail("ms_001").status_code == 200
        client.cookies.clear()

    def test_project_manager_can_access_managed_project_milestone(self, db_session):
        """pm@agency.com manages prj_001 (ms_001-ms_004) and prj_003 (ms_009-ms_012)."""
        login("pm@agency.com")
        assert get_milestone_detail("ms_001").status_code == 200
        assert get_milestone_detail("ms_009").status_code == 200
        client.cookies.clear()

    def test_project_manager_cannot_access_unmanaged_milestone(self, db_session):
        """pm@agency.com does NOT manage prj_002 (ms_005-ms_008)."""
        login("pm@agency.com")
        response = get_milestone_detail("ms_005")
        assert response.status_code == 403
        client.cookies.clear()

    def test_team_member_can_access_own_project_milestone(self, db_session):
        """copy@agency.com is on prj_001."""
        login("copy@agency.com")
        assert get_milestone_detail("ms_001").status_code == 200
        client.cookies.clear()

    def test_team_member_cannot_access_other_project_milestone(self, db_session):
        """copy@agency.com is NOT on prj_003."""
        login("copy@agency.com")
        response = get_milestone_detail("ms_009")
        assert response.status_code == 403
        client.cookies.clear()

    def test_client_can_access_own_project_milestone(self, db_session):
        """client@agency.com -> cli_001 -> prj_001."""
        login("client@agency.com")
        assert get_milestone_detail("ms_001").status_code == 200
        client.cookies.clear()

    def test_client_cannot_access_other_project_milestone(self, db_session):
        login("client@agency.com")
        response = get_milestone_detail("ms_005")
        assert response.status_code == 403
        client.cookies.clear()


class TestResponseStructure:
    def test_response_has_required_fields(self, db_session):
        login("owner@agency.com")
        data = get_milestone_detail("ms_001").json()
        for field in [
            "id",
            "projectId",
            "project",
            "title",
            "description",
            "dueDate",
            "status",
            "order",
            "tasks",
            "totalTasks",
            "completedTasks",
        ]:
            assert field in data, f"Missing field: {field}"
        client.cookies.clear()

    def test_project_has_required_fields(self, db_session):
        login("owner@agency.com")
        project = get_milestone_detail("ms_001").json()["project"]
        for field in ["id", "name", "status"]:
            assert field in project
        client.cookies.clear()

    def test_tasks_have_required_fields(self, db_session):
        login("owner@agency.com")
        tasks = get_milestone_detail("ms_001").json()["tasks"]
        if len(tasks) > 0:
            task = tasks[0]
            for field in [
                "id",
                "title",
                "description",
                "assignedTo",
                "assignedToName",
                "status",
                "priority",
                "dueDate",
                "completedAt",
            ]:
                assert field in task, f"Missing task field: {field}"
        client.cookies.clear()


class TestSeedData:
    def test_ms_001_has_correct_data(self, db_session):
        login("owner@agency.com")
        data = get_milestone_detail("ms_001").json()
        assert data["id"] == "ms_001"
        assert data["title"] == "Discovery & Research"
        assert data["status"] == "completed"
        assert data["projectId"] == "prj_001"
        client.cookies.clear()

    def test_ms_001_has_2_tasks(self, db_session):
        login("owner@agency.com")
        data = get_milestone_detail("ms_001").json()
        assert data["totalTasks"] == 2
        assert data["completedTasks"] == 2
        assert len(data["tasks"]) == 2
        client.cookies.clear()

    def test_ms_002_has_correct_task_counts(self, db_session):
        """ms_002 has 4 tasks, 1 completed."""
        login("owner@agency.com")
        data = get_milestone_detail("ms_002").json()
        assert data["totalTasks"] == 4
        assert data["completedTasks"] == 1
        client.cookies.clear()

    def test_project_info_matches(self, db_session):
        login("owner@agency.com")
        data = get_milestone_detail("ms_001").json()
        assert data["project"]["id"] == "prj_001"
        assert data["project"]["name"] == "NovaTech Dashboard Redesign"
        client.cookies.clear()

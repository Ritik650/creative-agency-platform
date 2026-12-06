"""
Tests for GET /api/tasks/{task_id}/milestone-tasks

Tests cover:
- Authentication (401)
- Role-based access control (200 / 403)
- 404 for missing tasks
- Response structure with completion stats
- Seed data verification
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def login(email: str, password: str = "123456"):
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, f"Login failed for {email}"


def get_milestone_tasks(task_id: str):
    return client.get(f"/api/tasks/{task_id}/milestone-tasks")


class TestAuthentication:
    def test_unauthenticated_returns_401(self):
        client.cookies.clear()
        response = get_milestone_tasks("tsk_001")
        assert response.status_code == 401

    def test_authenticated_returns_200(self):
        login("owner@agency.com")
        response = get_milestone_tasks("tsk_001")
        assert response.status_code == 200
        client.cookies.clear()


class TestNotFound:
    def test_nonexistent_task_returns_404(self):
        login("owner@agency.com")
        response = get_milestone_tasks("tsk_nonexistent")
        assert response.status_code == 404
        assert response.json()["detail"] == "Task not found"
        client.cookies.clear()


class TestRoleBasedAccessControl:
    def test_agency_owner_can_access_any_task(self):
        login("owner@agency.com")
        for task_id in ["tsk_001", "tsk_011", "tsk_021", "tsk_028"]:
            response = get_milestone_tasks(task_id)
            assert response.status_code == 200, f"Failed for {task_id}"
        client.cookies.clear()

    def test_ops_admin_can_access_any_task(self):
        login("ops@agency.com")
        for task_id in ["tsk_001", "tsk_015", "tsk_025"]:
            response = get_milestone_tasks(task_id)
            assert response.status_code == 200, f"Failed for {task_id}"
        client.cookies.clear()

    def test_project_manager_can_access_task_in_managed_project(self):
        login("pm@agency.com")
        response = get_milestone_tasks("tsk_001")
        assert response.status_code == 200
        response = get_milestone_tasks("tsk_021")
        assert response.status_code == 200
        client.cookies.clear()

    def test_project_manager_cannot_access_task_in_other_project(self):
        login("pm@agency.com")
        response = get_milestone_tasks("tsk_011")
        assert response.status_code == 403
        client.cookies.clear()

    def test_project_manager2_can_access_own_project_task(self):
        login("pm2@agency.com")
        response = get_milestone_tasks("tsk_011")
        assert response.status_code == 200
        client.cookies.clear()

    def test_project_manager2_cannot_access_other_project_task(self):
        login("pm2@agency.com")
        response = get_milestone_tasks("tsk_001")
        assert response.status_code == 403
        client.cookies.clear()

    def test_team_member_can_access_own_assigned_task(self):
        login("copy@agency.com")
        response = get_milestone_tasks("tsk_001")
        assert response.status_code == 200
        client.cookies.clear()

    def test_team_member_cannot_access_other_members_task(self):
        login("copy@agency.com")
        response = get_milestone_tasks("tsk_002")
        assert response.status_code == 403
        client.cookies.clear()

    def test_team_member_dev_can_access_own_task(self):
        login("dev@agency.com")
        response = get_milestone_tasks("tsk_002")
        assert response.status_code == 200
        client.cookies.clear()

    def test_client_can_access_task_in_own_project(self):
        login("client@agency.com")
        response = get_milestone_tasks("tsk_001")
        assert response.status_code == 200
        client.cookies.clear()

    def test_client_cannot_access_task_in_other_project(self):
        login("client@agency.com")
        response = get_milestone_tasks("tsk_011")
        assert response.status_code == 403
        client.cookies.clear()

    def test_client2_can_access_own_project_task(self):
        login("client2@agency.com")
        response = get_milestone_tasks("tsk_011")
        assert response.status_code == 200
        client.cookies.clear()


class TestResponseStructure:
    def test_response_has_required_fields(self):
        login("owner@agency.com")
        data = get_milestone_tasks("tsk_001").json()
        for field in (
            "milestoneId",
            "milestoneTitle",
            "tasks",
            "completedCount",
            "totalCount",
            "completionPercent",
        ):
            assert field in data, f"Missing field: {field}"
        client.cookies.clear()

    def test_tasks_is_list(self):
        login("owner@agency.com")
        data = get_milestone_tasks("tsk_001").json()
        assert isinstance(data["tasks"], list)
        client.cookies.clear()

    def test_task_item_has_required_fields(self):
        login("owner@agency.com")
        data = get_milestone_tasks("tsk_001").json()
        if len(data["tasks"]) > 0:
            task = data["tasks"][0]
            for field in ("id", "title", "status"):
                assert field in task, f"Missing task field: {field}"
        client.cookies.clear()

    def test_completion_stats_are_integers(self):
        login("owner@agency.com")
        data = get_milestone_tasks("tsk_001").json()
        assert isinstance(data["completedCount"], int)
        assert isinstance(data["totalCount"], int)
        assert isinstance(data["completionPercent"], int)
        client.cookies.clear()

    def test_completion_stats_are_consistent(self):
        login("owner@agency.com")
        data = get_milestone_tasks("tsk_001").json()
        assert data["completedCount"] <= data["totalCount"]
        assert 0 <= data["completionPercent"] <= 100
        client.cookies.clear()

    def test_no_server_error_on_valid_request(self):
        login("owner@agency.com")
        assert get_milestone_tasks("tsk_001").status_code < 500
        client.cookies.clear()


class TestSeedData:
    def test_tsk_001_milestone_ms_001(self):
        """tsk_001 is in ms_001 (Discovery & Research)."""
        login("owner@agency.com")
        data = get_milestone_tasks("tsk_001").json()
        assert data["milestoneId"] == "ms_001"
        assert data["milestoneTitle"] == "Discovery & Research"
        client.cookies.clear()

    def test_ms_001_has_correct_tasks(self):
        """ms_001 has tsk_001 and tsk_002."""
        login("owner@agency.com")
        data = get_milestone_tasks("tsk_001").json()
        task_ids = [t["id"] for t in data["tasks"]]
        assert "tsk_001" in task_ids
        assert "tsk_002" in task_ids
        client.cookies.clear()

    def test_ms_001_completion_stats(self):
        """ms_001 has 2 tasks, both done."""
        login("owner@agency.com")
        data = get_milestone_tasks("tsk_001").json()
        assert data["totalCount"] == 2
        assert data["completedCount"] == 2
        assert data["completionPercent"] == 100
        client.cookies.clear()

    def test_tsk_003_milestone_ms_002(self):
        """tsk_003 is in ms_002 (Design Phase)."""
        login("owner@agency.com")
        data = get_milestone_tasks("tsk_003").json()
        assert data["milestoneId"] == "ms_002"
        assert data["milestoneTitle"] == "Design & Prototyping"
        client.cookies.clear()

    def test_ms_002_has_multiple_tasks(self):
        """ms_002 has multiple tasks."""
        login("owner@agency.com")
        data = get_milestone_tasks("tsk_003").json()
        assert data["totalCount"] >= 3
        task_ids = [t["id"] for t in data["tasks"]]
        assert "tsk_003" in task_ids
        assert "tsk_004" in task_ids
        client.cookies.clear()

    def test_tasks_ordered_by_title(self):
        """Tasks should be ordered by title."""
        login("owner@agency.com")
        data = get_milestone_tasks("tsk_003").json()
        titles = [t["title"] for t in data["tasks"]]
        assert titles == sorted(titles)
        client.cookies.clear()

    def test_completion_percent_calculation(self):
        """Completion percent should be calculated correctly."""
        login("owner@agency.com")
        data = get_milestone_tasks("tsk_003").json()
        if data["totalCount"] > 0:
            expected_percent = round(
                (data["completedCount"] / data["totalCount"]) * 100
            )
            assert data["completionPercent"] == expected_percent
        client.cookies.clear()

    def test_milestone_title_is_resolved(self):
        """Milestone title should be a non-empty string."""
        login("owner@agency.com")
        data = get_milestone_tasks("tsk_001").json()
        assert isinstance(data["milestoneTitle"], str)
        assert len(data["milestoneTitle"]) > 0
        client.cookies.clear()

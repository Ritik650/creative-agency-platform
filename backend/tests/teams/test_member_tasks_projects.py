"""
Tests for the Team Member Tasks and Projects API endpoints.
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


# =========================
# Helper Functions
# =========================


def login(email: str, password: str = "123456"):
    """Login and set cookies on the client instance."""
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, f"Login failed for {email}"


# =====================================================
# MEMBER TASKS TESTS
# =====================================================


class TestMemberTasksAuth:
    """Tests for member tasks authentication."""

    def test_unauthenticated_returns_401(self):
        client.cookies.clear()
        response = client.get("/api/teams/members/usr_005/tasks")
        assert response.status_code == 401

    def test_agency_owner_can_access(self):
        login("owner@agency.com")
        response = client.get("/api/teams/members/usr_005/tasks")
        assert response.status_code == 200
        client.cookies.clear()

    def test_ops_admin_can_access(self):
        login("ops@agency.com")
        response = client.get("/api/teams/members/usr_005/tasks")
        assert response.status_code == 200
        client.cookies.clear()

    def test_project_manager_cannot_access(self):
        login("pm@agency.com")
        response = client.get("/api/teams/members/usr_005/tasks")
        assert response.status_code == 403
        data = response.json()
        assert data["detail"] == "You don't have access to this resource"
        client.cookies.clear()

    def test_team_member_cannot_access(self):
        login("team@agency.com")
        response = client.get("/api/teams/members/usr_005/tasks")
        assert response.status_code == 403
        data = response.json()
        assert data["detail"] == "You don't have access to this resource"
        client.cookies.clear()

    def test_client_cannot_access(self):
        login("client@agency.com")
        response = client.get("/api/teams/members/usr_005/tasks")
        assert response.status_code == 403
        data = response.json()
        assert data["detail"] == "You don't have access to this resource"
        client.cookies.clear()

    def test_nonexistent_member_returns_404(self):
        login("owner@agency.com")
        response = client.get("/api/teams/members/usr_nonexistent/tasks")
        assert response.status_code == 404
        data = response.json()
        assert data["detail"] == "Member not found"
        client.cookies.clear()


class TestMemberTasksStructure:
    """Tests for member tasks response structure."""

    def test_response_has_tasks_list(self):
        login("owner@agency.com")
        response = client.get("/api/teams/members/usr_005/tasks")
        data = response.json()
        assert "tasks" in data
        assert isinstance(data["tasks"], list)
        client.cookies.clear()

    def test_task_has_required_fields(self):
        login("owner@agency.com")
        response = client.get("/api/teams/members/usr_005/tasks")
        data = response.json()

        for task in data["tasks"]:
            assert "id" in task
            assert "projectId" in task
            assert "milestoneId" in task
            assert "title" in task
            assert "description" in task
            assert "assignedTo" in task
            assert "status" in task
            assert "priority" in task
            assert "estimatedHours" in task
            assert "loggedHours" in task
            assert "dueDate" in task
            assert "tags" in task
        client.cookies.clear()

    def test_task_field_types(self):
        login("owner@agency.com")
        response = client.get("/api/teams/members/usr_005/tasks")
        data = response.json()

        for task in data["tasks"]:
            assert isinstance(task["id"], str)
            assert isinstance(task["projectId"], str)
            assert isinstance(task["title"], str)
            assert isinstance(task["status"], str)
            assert isinstance(task["priority"], str)
            assert isinstance(task["estimatedHours"], int)
            assert isinstance(task["loggedHours"], int)
            assert isinstance(task["tags"], list)
            assert task["dueDate"] is None or isinstance(task["dueDate"], str)
        client.cookies.clear()

    def test_all_tasks_belong_to_member(self):
        login("owner@agency.com")
        response = client.get("/api/teams/members/usr_005/tasks")
        data = response.json()

        for task in data["tasks"]:
            assert task["assignedTo"] == "usr_005"
        client.cookies.clear()


class TestMemberTasksCorrectness:
    """Tests for member tasks data correctness."""

    def test_member_with_tasks_returns_data(self):
        login("owner@agency.com")
        response = client.get("/api/teams/members/usr_005/tasks")
        data = response.json()
        assert len(data["tasks"]) >= 6
        client.cookies.clear()

    def test_user_with_no_tasks_returns_empty(self):
        login("owner@agency.com")
        response = client.get("/api/teams/members/usr_001/tasks")
        data = response.json()
        assert data["tasks"] == []
        client.cookies.clear()

    def test_valid_status_values(self):
        login("owner@agency.com")
        response = client.get("/api/teams/members/usr_005/tasks")
        data = response.json()

        valid_statuses = {"todo", "in_progress", "in_review", "done", "blocked"}
        for task in data["tasks"]:
            assert task["status"] in valid_statuses
        client.cookies.clear()

    def test_valid_priority_values(self):
        login("owner@agency.com")
        response = client.get("/api/teams/members/usr_005/tasks")
        data = response.json()

        valid_priorities = {"low", "medium", "high", "urgent"}
        for task in data["tasks"]:
            assert task["priority"] in valid_priorities
        client.cookies.clear()

    def test_no_negative_values(self):
        login("owner@agency.com")
        response = client.get("/api/teams/members/usr_005/tasks")
        data = response.json()

        for task in data["tasks"]:
            assert task["estimatedHours"] >= 0
            assert task["loggedHours"] >= 0
        client.cookies.clear()

    def test_tasks_ordered_by_priority(self):
        login("owner@agency.com")
        response = client.get("/api/teams/members/usr_005/tasks")
        data = response.json()

        priority_order = {"urgent": 1, "high": 2, "medium": 3, "low": 4}
        priorities = [priority_order.get(t["priority"], 5) for t in data["tasks"]]
        assert priorities == sorted(priorities)
        client.cookies.clear()

    def test_multiple_requests_consistent(self):
        login("owner@agency.com")
        r1 = client.get("/api/teams/members/usr_005/tasks")
        r2 = client.get("/api/teams/members/usr_005/tasks")
        assert r1.json() == r2.json()
        client.cookies.clear()


# =====================================================
# MEMBER PROJECTS TESTS
# =====================================================


class TestMemberProjectsAuth:
    """Tests for member projects authentication."""

    def test_unauthenticated_returns_401(self):
        client.cookies.clear()
        response = client.get("/api/teams/members/usr_005/projects")
        assert response.status_code == 401

    def test_agency_owner_can_access(self):
        login("owner@agency.com")
        response = client.get("/api/teams/members/usr_005/projects")
        assert response.status_code == 200
        client.cookies.clear()

    def test_ops_admin_can_access(self):
        login("ops@agency.com")
        response = client.get("/api/teams/members/usr_005/projects")
        assert response.status_code == 200
        client.cookies.clear()

    def test_project_manager_cannot_access(self):
        login("pm@agency.com")
        response = client.get("/api/teams/members/usr_005/projects")
        assert response.status_code == 403
        data = response.json()
        assert data["detail"] == "You don't have access to this resource"
        client.cookies.clear()

    def test_team_member_cannot_access(self):
        login("team@agency.com")
        response = client.get("/api/teams/members/usr_005/projects")
        assert response.status_code == 403
        data = response.json()
        assert data["detail"] == "You don't have access to this resource"
        client.cookies.clear()

    def test_client_cannot_access(self):
        login("client@agency.com")
        response = client.get("/api/teams/members/usr_005/projects")
        assert response.status_code == 403
        data = response.json()
        assert data["detail"] == "You don't have access to this resource"
        client.cookies.clear()

    def test_nonexistent_member_returns_404(self):
        login("owner@agency.com")
        response = client.get("/api/teams/members/usr_nonexistent/projects")
        assert response.status_code == 404
        data = response.json()
        assert data["detail"] == "Member not found"
        client.cookies.clear()


class TestMemberProjectsStructure:
    """Tests for member projects response structure."""

    def test_response_has_projects_list(self):
        login("owner@agency.com")
        response = client.get("/api/teams/members/usr_005/projects")
        data = response.json()
        assert "projects" in data
        assert isinstance(data["projects"], list)
        client.cookies.clear()

    def test_project_has_required_fields(self):
        login("owner@agency.com")
        response = client.get("/api/teams/members/usr_005/projects")
        data = response.json()

        for project in data["projects"]:
            assert "id" in project
            assert "name" in project
            assert "status" in project
            assert "startDate" in project
            assert "endDate" in project
            assert "role" in project
            assert "taskCount" in project
            assert "doneTaskCount" in project
        client.cookies.clear()

    def test_project_field_types(self):
        login("owner@agency.com")
        response = client.get("/api/teams/members/usr_005/projects")
        data = response.json()

        for project in data["projects"]:
            assert isinstance(project["id"], str)
            assert isinstance(project["name"], str)
            assert isinstance(project["status"], str)
            assert isinstance(project["role"], str)
            assert isinstance(project["taskCount"], int)
            assert isinstance(project["doneTaskCount"], int)
            assert project["startDate"] is None or isinstance(project["startDate"], str)
            assert project["endDate"] is None or isinstance(project["endDate"], str)
        client.cookies.clear()


class TestMemberProjectsCorrectness:
    """Tests for member projects data correctness."""

    def test_member_has_projects(self):
        login("owner@agency.com")
        response = client.get("/api/teams/members/usr_005/projects")
        data = response.json()
        assert len(data["projects"]) >= 4
        client.cookies.clear()

    def test_pm_has_pm_role(self):
        login("owner@agency.com")
        response = client.get("/api/teams/members/usr_003/projects")
        data = response.json()
        pm_projects = [p for p in data["projects"] if p["role"] == "pm"]
        assert len(pm_projects) >= 1
        client.cookies.clear()

    def test_task_counts_consistent(self):
        login("owner@agency.com")
        response = client.get("/api/teams/members/usr_005/projects")
        data = response.json()

        for project in data["projects"]:
            assert project["taskCount"] >= project["doneTaskCount"]
            assert project["taskCount"] >= 0
            assert project["doneTaskCount"] >= 0
        client.cookies.clear()

    def test_user_with_no_projects_returns_empty(self):
        login("owner@agency.com")
        response = client.get("/api/teams/members/usr_001/projects")
        data = response.json()
        assert data["projects"] == []
        client.cookies.clear()

    def test_valid_role_values(self):
        login("owner@agency.com")
        response = client.get("/api/teams/members/usr_005/projects")
        data = response.json()

        for project in data["projects"]:
            assert project["role"] in ("pm", "member")
        client.cookies.clear()

    def test_multiple_requests_consistent(self):
        login("owner@agency.com")
        r1 = client.get("/api/teams/members/usr_005/projects")
        r2 = client.get("/api/teams/members/usr_005/projects")
        assert r1.json() == r2.json()
        client.cookies.clear()

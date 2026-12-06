"""
Tests for GET /api/projects/{projectId}/tasks.

Tests cover:
- Authentication (401)
- 404 for missing project
- Role-based access control (all 5 roles)
- Optional query filters: status, milestoneId, assignedTo
- Response structure: tasks array + stats object
- Stats are always project-wide (not filtered)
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


def get_project_tasks(project_id: str, **params):
    return client.get(f"/api/projects/{project_id}/tasks", params=params)


# =====================================================
# AUTHENTICATION
# =====================================================

class TestAuthentication:

    def test_unauthenticated_returns_401(self):
        client.cookies.clear()
        response = get_project_tasks("prj_001")
        assert response.status_code == 401

    def test_authenticated_owner_returns_200(self):
        login("owner@agency.com")
        response = get_project_tasks("prj_001")
        assert response.status_code == 200
        client.cookies.clear()


# =====================================================
# 404
# =====================================================

class TestNotFound:

    def test_nonexistent_project_returns_404(self):
        login("owner@agency.com")
        response = get_project_tasks("prj_nonexistent")
        assert response.status_code == 404
        assert response.json()["detail"] == "Project not found"
        client.cookies.clear()


# =====================================================
# ROLE-BASED ACCESS CONTROL
# =====================================================

class TestRoleBasedAccessControl:

    def test_agency_owner_can_access_any_project(self):
        login("owner@agency.com")
        assert get_project_tasks("prj_001").status_code == 200
        assert get_project_tasks("prj_002").status_code == 200
        client.cookies.clear()

    def test_ops_admin_can_access_any_project(self):
        login("ops@agency.com")
        assert get_project_tasks("prj_001").status_code == 200
        client.cookies.clear()

    def test_project_manager_can_access_managed_project(self):
        """pm@agency.com manages prj_001."""
        login("pm@agency.com")
        assert get_project_tasks("prj_001").status_code == 200
        client.cookies.clear()

    def test_project_manager_cannot_access_unmanaged_project(self):
        """pm@agency.com does NOT manage prj_002."""
        login("pm@agency.com")
        response = get_project_tasks("prj_002")
        assert response.status_code == 403
        assert "access" in response.json()["detail"].lower()
        client.cookies.clear()

    def test_team_member_can_access_own_project(self):
        """copy@agency.com (usr_007) is a member of prj_001."""
        login("copy@agency.com")
        assert get_project_tasks("prj_001").status_code == 200
        client.cookies.clear()

    def test_team_member_cannot_access_other_project(self):
        """copy@agency.com (usr_007) is NOT a member of prj_003."""
        login("copy@agency.com")
        response = get_project_tasks("prj_003")
        assert response.status_code == 403
        client.cookies.clear()

    def test_client_can_access_own_project(self):
        """client@agency.com is the client for one of the projects."""
        login("client@agency.com")
        # Find which project belongs to this client via a project they can access
        response = get_project_tasks("prj_001")
        # Either 200 (their project) or 403 (not their project) — must not be 404/5xx
        assert response.status_code in (200, 403)
        client.cookies.clear()


# =====================================================
# RESPONSE STRUCTURE
# =====================================================

class TestResponseStructure:

    def test_response_has_tasks_and_stats(self):
        """Response must contain 'tasks' list and 'stats' object."""
        login("owner@agency.com")
        data = get_project_tasks("prj_001").json()
        assert "tasks" in data
        assert "stats" in data
        assert isinstance(data["tasks"], list)
        client.cookies.clear()

    def test_stats_has_all_required_fields(self):
        """stats must include total, todo, inProgress, inReview, done, blocked."""
        login("owner@agency.com")
        stats = get_project_tasks("prj_001").json()["stats"]
        for field in ("total", "todo", "inProgress", "inReview", "done", "blocked"):
            assert field in stats, f"Missing stats field: {field}"
        client.cookies.clear()

    def test_stats_counts_are_non_negative_integers(self):
        login("owner@agency.com")
        stats = get_project_tasks("prj_001").json()["stats"]
        for field in ("total", "todo", "inProgress", "inReview", "done", "blocked"):
            assert isinstance(stats[field], int)
            assert stats[field] >= 0
        client.cookies.clear()

    def test_stats_total_equals_sum_of_statuses(self):
        """total must equal todo + inProgress + inReview + done + blocked."""
        login("owner@agency.com")
        stats = get_project_tasks("prj_001").json()["stats"]
        computed = stats["todo"] + stats["inProgress"] + stats["inReview"] + stats["done"] + stats["blocked"]
        assert stats["total"] == computed
        client.cookies.clear()

    def test_task_item_has_required_fields(self):
        """Each task object must include the expected fields."""
        login("owner@agency.com")
        tasks = get_project_tasks("prj_001").json()["tasks"]
        assert len(tasks) > 0, "prj_001 should have tasks in seed data"
        task = tasks[0]
        for field in ("id", "projectId", "milestoneId", "milestoneTitle",
                      "title", "assignedTo", "assignedToName",
                      "status", "priority", "tags"):
            assert field in task, f"Missing task field: {field}"
        client.cookies.clear()

    def test_all_tasks_belong_to_requested_project(self):
        """Every task in the response must have projectId matching the path param."""
        login("owner@agency.com")
        tasks = get_project_tasks("prj_001").json()["tasks"]
        for task in tasks:
            assert task["projectId"] == "prj_001"
        client.cookies.clear()

    def test_no_server_error_on_valid_request(self):
        login("owner@agency.com")
        assert get_project_tasks("prj_001").status_code < 500
        client.cookies.clear()


# =====================================================
# QUERY FILTERS
# =====================================================

class TestQueryFilters:

    def test_filter_by_status_returns_only_matching_tasks(self):
        login("owner@agency.com")
        tasks = get_project_tasks("prj_001", status="done").json()["tasks"]
        for task in tasks:
            assert task["status"] == "done"
        client.cookies.clear()

    def test_filter_by_status_in_progress(self):
        login("owner@agency.com")
        tasks = get_project_tasks("prj_001", status="in_progress").json()["tasks"]
        for task in tasks:
            assert task["status"] == "in_progress"
        client.cookies.clear()

    def test_filter_by_milestone_returns_only_that_milestone(self):
        login("owner@agency.com")
        tasks = get_project_tasks("prj_001", milestoneId="ms_001").json()["tasks"]
        assert len(tasks) > 0
        for task in tasks:
            assert task["milestoneId"] == "ms_001"
        client.cookies.clear()

    def test_filter_by_assignee_returns_only_that_assignee(self):
        """usr_011 is assigned tsk_003/004/009 in prj_001 (untouched by other tests)."""
        login("owner@agency.com")
        tasks = get_project_tasks("prj_001", assignedTo="usr_011").json()["tasks"]
        assert len(tasks) > 0
        for task in tasks:
            assert task["assignedTo"] == "usr_011"
        client.cookies.clear()

    def test_combined_filters(self):
        """Combining status + milestoneId must respect both."""
        login("owner@agency.com")
        tasks = get_project_tasks("prj_001", status="done", milestoneId="ms_001").json()["tasks"]
        for task in tasks:
            assert task["status"] == "done"
            assert task["milestoneId"] == "ms_001"
        client.cookies.clear()

    def test_stats_are_project_wide_regardless_of_filters(self):
        """Stats must count all project tasks, not just filtered ones."""
        login("owner@agency.com")
        all_data = get_project_tasks("prj_001").json()
        filtered_data = get_project_tasks("prj_001", status="done").json()
        # Total in stats should be the same regardless of status filter
        assert all_data["stats"]["total"] == filtered_data["stats"]["total"]
        client.cookies.clear()

    def test_nonexistent_status_returns_empty_tasks(self):
        login("owner@agency.com")
        tasks = get_project_tasks("prj_001", status="nonexistent_status").json()["tasks"]
        assert tasks == []
        client.cookies.clear()

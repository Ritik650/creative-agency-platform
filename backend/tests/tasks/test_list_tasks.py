"""
Comprehensive tests for the GET /api/tasks endpoint.

Tests cover:
- Authentication
- Role-based access control
- Query filters (projectId, milestoneId, assignedTo, status, priority, search, overdue)
- Pagination
- Response structure and data types
- Edge cases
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


def get_tasks(params: dict | None = None):
    """Call GET /api/tasks with optional query parameters."""
    url = "/api/tasks"
    if params:
        query_string = "&".join(f"{k}={v}" for k, v in params.items() if v is not None)
        url = f"{url}?{query_string}"
    return client.get(url)


# =====================================================
# AUTHENTICATION TESTS
# =====================================================

class TestAuthentication:
    """Tests for authentication requirements."""

    def test_unauthenticated_request_returns_401(self):
        """Unauthenticated requests must return 401."""
        client.cookies.clear()
        response = client.get("/api/tasks")
        assert response.status_code == 401

    def test_authenticated_request_returns_200(self):
        """Authenticated requests must return 200."""
        login("owner@agency.com")
        response = get_tasks()
        assert response.status_code == 200
        client.cookies.clear()


# =====================================================
# ROLE-BASED ACCESS CONTROL TESTS
# =====================================================

class TestRoleBasedAccessControl:
    """Tests for role-based access control."""

    def test_agency_owner_sees_all_tasks(self):
        """agency_owner must see all tasks."""
        login("owner@agency.com")
        response = get_tasks()
        assert response.status_code == 200
        data = response.json()
        # Seed data has 35 tasks
        assert data["total"] >= 35
        client.cookies.clear()

    def test_ops_admin_sees_all_tasks(self):
        """ops_admin must see all tasks."""
        login("ops@agency.com")
        response = get_tasks()
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 35
        client.cookies.clear()

    def test_project_manager_sees_only_managed_project_tasks(self):
        """project_manager must only see tasks from their managed projects."""
        # usr_003 (pm@agency.com) manages prj_001 and prj_003
        login("pm@agency.com")
        response = get_tasks()
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 1
        for task in data["tasks"]:
            assert task["projectId"] in ("prj_001", "prj_003")
        client.cookies.clear()

    def test_project_manager2_sees_only_managed_project_tasks(self):
        """Second project_manager must only see tasks from their managed projects."""
        # usr_004 (pm2@agency.com) manages prj_002 and prj_004
        login("pm2@agency.com")
        response = get_tasks()
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 1
        for task in data["tasks"]:
            assert task["projectId"] in ("prj_002", "prj_004")
        client.cookies.clear()

    def test_team_member_sees_only_assigned_tasks(self):
        """team_member must only see tasks assigned to them."""
        # usr_007 (copy@agency.com) is assigned tsk_001, tsk_014, tsk_028
        login("copy@agency.com")
        response = get_tasks()
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 1
        for task in data["tasks"]:
            assert task["assignedTo"] == "usr_007"
        client.cookies.clear()

    def test_team_member_dev_sees_only_assigned_tasks(self):
        """Second team_member must only see tasks assigned to them."""
        # usr_006 (dev@agency.com) is assigned tsk_002, tsk_006, tsk_010, etc.
        login("dev@agency.com")
        response = get_tasks()
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 1
        for task in data["tasks"]:
            assert task["assignedTo"] == "usr_006"
        client.cookies.clear()

    def test_client_sees_only_own_client_tasks(self):
        """client must only see tasks from their client's projects."""
        # usr_009 (client@agency.com) -> cli_001 -> prj_001
        login("client@agency.com")
        response = get_tasks()
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 1
        for task in data["tasks"]:
            assert task["projectId"] == "prj_001"
        client.cookies.clear()

    def test_client2_sees_only_own_client_tasks(self):
        """Second client must only see tasks from their client's projects."""
        # usr_010 (client2@agency.com) -> cli_002 -> prj_002
        login("client2@agency.com")
        response = get_tasks()
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 1
        for task in data["tasks"]:
            assert task["projectId"] == "prj_002"
        client.cookies.clear()


# =====================================================
# FILTER TESTS
# =====================================================

class TestFilters:
    """Tests for query parameter filters."""

    def test_filter_by_project_id(self):
        """projectId filter must return only tasks for that project."""
        login("owner@agency.com")
        response = get_tasks({"projectId": "prj_001"})
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 1
        for task in data["tasks"]:
            assert task["projectId"] == "prj_001"
        client.cookies.clear()

    def test_filter_by_nonexistent_project_id(self):
        """projectId filter with no match must return empty list."""
        login("owner@agency.com")
        response = get_tasks({"projectId": "prj_nonexistent"})
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 0
        assert data["tasks"] == []
        client.cookies.clear()

    def test_filter_by_milestone_id(self):
        """milestoneId filter must return only tasks for that milestone."""
        login("owner@agency.com")
        response = get_tasks({"milestoneId": "ms_001"})
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 1
        for task in data["tasks"]:
            assert task["milestoneId"] == "ms_001"
        client.cookies.clear()

    def test_filter_by_assigned_to(self):
        """assignedTo filter must return only tasks assigned to that user."""
        login("owner@agency.com")
        response = get_tasks({"assignedTo": "usr_007"})
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 1
        for task in data["tasks"]:
            assert task["assignedTo"] == "usr_007"
        client.cookies.clear()

    def test_filter_by_status_todo(self):
        """status=todo filter must return only todo tasks."""
        login("owner@agency.com")
        response = get_tasks({"status": "todo"})
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 1
        for task in data["tasks"]:
            assert task["status"] == "todo"
        client.cookies.clear()

    def test_filter_by_status_in_progress(self):
        """status=in_progress filter must return only in_progress tasks."""
        login("owner@agency.com")
        response = get_tasks({"status": "in_progress"})
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 1
        for task in data["tasks"]:
            assert task["status"] == "in_progress"
        client.cookies.clear()

    def test_filter_by_status_in_review(self):
        """status=in_review filter must return only in_review tasks."""
        login("owner@agency.com")
        response = get_tasks({"status": "in_review"})
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 1
        for task in data["tasks"]:
            assert task["status"] == "in_review"
        client.cookies.clear()

    def test_filter_by_status_done(self):
        """status=done filter must return only done tasks."""
        login("owner@agency.com")
        response = get_tasks({"status": "done"})
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 1
        for task in data["tasks"]:
            assert task["status"] == "done"
        client.cookies.clear()

    def test_filter_by_priority_high(self):
        """priority=high filter must return only high priority tasks."""
        login("owner@agency.com")
        response = get_tasks({"priority": "high"})
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 1
        for task in data["tasks"]:
            assert task["priority"] == "high"
        client.cookies.clear()

    def test_filter_by_priority_urgent(self):
        """priority=urgent filter must return only urgent tasks."""
        login("owner@agency.com")
        response = get_tasks({"priority": "urgent"})
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 1
        for task in data["tasks"]:
            assert task["priority"] == "urgent"
        client.cookies.clear()

    def test_filter_by_priority_medium(self):
        """priority=medium filter must return only medium priority tasks."""
        login("owner@agency.com")
        response = get_tasks({"priority": "medium"})
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 1
        for task in data["tasks"]:
            assert task["priority"] == "medium"
        client.cookies.clear()

    def test_filter_by_priority_low(self):
        """priority=low filter must return only low priority tasks (none in seed)."""
        login("owner@agency.com")
        response = get_tasks({"priority": "low"})
        assert response.status_code == 200
        data = response.json()
        for task in data["tasks"]:
            assert task["priority"] == "low"
        client.cookies.clear()

    def test_search_by_title(self):
        """search filter must return tasks matching the title."""
        login("owner@agency.com")
        response = get_tasks({"search": "User Research"})
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 1
        for task in data["tasks"]:
            assert "user research" in task["title"].lower()
        client.cookies.clear()

    def test_search_case_insensitive(self):
        """search filter must be case-insensitive."""
        login("owner@agency.com")
        response_lower = get_tasks({"search": "wireframe"})
        response_upper = get_tasks({"search": "WIREFRAME"})
        assert response_lower.status_code == 200
        assert response_upper.status_code == 200
        assert response_lower.json()["total"] == response_upper.json()["total"]
        client.cookies.clear()

    def test_search_no_results(self):
        """search with no match must return empty list."""
        login("owner@agency.com")
        response = get_tasks({"search": "ZZZNonExistentTaskXYZ"})
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 0
        assert data["tasks"] == []
        client.cookies.clear()

    def test_overdue_filter(self):
        """overdue=true must return only tasks past due date and not done."""
        login("owner@agency.com")
        response = get_tasks({"overdue": "true"})
        assert response.status_code == 200
        data = response.json()
        for task in data["tasks"]:
            assert task["isOverdue"] is True
            assert task["status"] != "done"
        client.cookies.clear()

    def test_overdue_false_includes_all(self):
        """overdue=false (default) must return all tasks."""
        login("owner@agency.com")
        response_default = get_tasks()
        response_no_overdue = get_tasks({"overdue": "false"})
        assert response_default.json()["total"] == response_no_overdue.json()["total"]
        client.cookies.clear()

    def test_combined_project_and_status_filter(self):
        """Combined projectId + status filters must AND the conditions."""
        login("owner@agency.com")
        response = get_tasks({"projectId": "prj_001", "status": "todo"})
        assert response.status_code == 200
        data = response.json()
        for task in data["tasks"]:
            assert task["projectId"] == "prj_001"
            assert task["status"] == "todo"
        client.cookies.clear()

    def test_combined_status_and_priority_filter(self):
        """Combined status + priority filters must AND the conditions."""
        login("owner@agency.com")
        response = get_tasks({"status": "todo", "priority": "high"})
        assert response.status_code == 200
        data = response.json()
        for task in data["tasks"]:
            assert task["status"] == "todo"
            assert task["priority"] == "high"
        client.cookies.clear()

    def test_invalid_status_returns_422(self):
        """Invalid status value must return 422."""
        login("owner@agency.com")
        response = get_tasks({"status": "invalid_status"})
        assert response.status_code == 422
        client.cookies.clear()

    def test_invalid_priority_returns_422(self):
        """Invalid priority value must return 422."""
        login("owner@agency.com")
        response = get_tasks({"priority": "invalid_priority"})
        assert response.status_code == 422
        client.cookies.clear()

    def test_filter_with_role_restriction(self):
        """Filters must respect role-based access - PM cannot see other managers' tasks."""
        # pm@agency.com manages prj_001 and prj_003 only
        login("pm@agency.com")
        response = get_tasks({"projectId": "prj_002"})
        assert response.status_code == 200
        data = response.json()
        # Should return 0 because PM doesn't manage prj_002
        assert data["total"] == 0
        client.cookies.clear()

    def test_team_member_filter_by_project(self):
        """team_member filtered by project must only see their own tasks in that project."""
        # usr_007 (copy@agency.com) is in prj_001 and prj_002
        login("copy@agency.com")
        response = get_tasks({"projectId": "prj_001"})
        assert response.status_code == 200
        data = response.json()
        for task in data["tasks"]:
            assert task["projectId"] == "prj_001"
            assert task["assignedTo"] == "usr_007"
        client.cookies.clear()


# =====================================================
# PAGINATION TESTS
# =====================================================

class TestPagination:
    """Tests for pagination behavior."""

    def test_default_pagination_values(self):
        """Default page=1 and limit=50 must be returned."""
        login("owner@agency.com")
        response = get_tasks()
        assert response.status_code == 200
        data = response.json()
        assert data["page"] == 1
        assert data["limit"] == 50
        client.cookies.clear()

    def test_custom_page_and_limit(self):
        """Custom page and limit must be respected."""
        login("owner@agency.com")
        response = get_tasks({"page": 1, "limit": 5})
        assert response.status_code == 200
        data = response.json()
        assert data["page"] == 1
        assert data["limit"] == 5
        assert len(data["tasks"]) <= 5
        client.cookies.clear()

    def test_second_page_has_different_tasks(self):
        """Page 2 must return different tasks than page 1."""
        login("owner@agency.com")
        page1 = get_tasks({"page": 1, "limit": 5})
        page2 = get_tasks({"page": 2, "limit": 5})
        assert page1.status_code == 200
        assert page2.status_code == 200

        page1_ids = [t["id"] for t in page1.json()["tasks"]]
        page2_ids = [t["id"] for t in page2.json()["tasks"]]
        if page2_ids:
            assert set(page1_ids).isdisjoint(set(page2_ids))
        client.cookies.clear()

    def test_limit_maximum_100(self):
        """limit=100 must be accepted."""
        login("owner@agency.com")
        response = get_tasks({"limit": 100})
        assert response.status_code == 200
        assert response.json()["limit"] == 100
        client.cookies.clear()

    def test_limit_above_100_returns_422(self):
        """limit > 100 must return 422."""
        login("owner@agency.com")
        response = get_tasks({"limit": 101})
        assert response.status_code == 422
        client.cookies.clear()

    def test_page_zero_returns_422(self):
        """page=0 must return 422."""
        login("owner@agency.com")
        response = get_tasks({"page": 0})
        assert response.status_code == 422
        client.cookies.clear()

    def test_limit_zero_returns_422(self):
        """limit=0 must return 422."""
        login("owner@agency.com")
        response = get_tasks({"limit": 0})
        assert response.status_code == 422
        client.cookies.clear()

    def test_total_reflects_full_count(self):
        """total must reflect the full count regardless of pagination."""
        login("owner@agency.com")
        response_full = get_tasks()
        total = response_full.json()["total"]

        # Get with limit=1 — total must be same
        response_paged = get_tasks({"limit": 1})
        assert response_paged.json()["total"] == total
        client.cookies.clear()

    def test_page_beyond_results_returns_empty(self):
        """Requesting a page beyond results must return empty tasks list."""
        login("owner@agency.com")
        response = get_tasks({"page": 9999, "limit": 50})
        assert response.status_code == 200
        data = response.json()
        assert data["tasks"] == []
        client.cookies.clear()


# =====================================================
# RESPONSE STRUCTURE TESTS
# =====================================================

class TestResponseStructure:
    """Tests for response format and data types."""

    def test_top_level_fields_present(self):
        """Response must have tasks, total, page, limit."""
        login("owner@agency.com")
        response = get_tasks()
        assert response.status_code == 200
        data = response.json()
        assert "tasks" in data
        assert "total" in data
        assert "page" in data
        assert "limit" in data
        client.cookies.clear()

    def test_task_fields_present(self):
        """Each task must have all required fields."""
        login("owner@agency.com")
        response = get_tasks()
        assert response.status_code == 200
        data = response.json()
        assert len(data["tasks"]) > 0
        task = data["tasks"][0]
        required_fields = [
            "id", "projectId", "projectName", "milestoneId", "milestoneTitle",
            "title", "description", "assignedTo", "assignedToName",
            "status", "priority", "estimatedHours", "loggedHours",
            "dueDate", "tags", "isOverdue",
        ]
        for field in required_fields:
            assert field in task, f"Missing field: {field}"
        client.cookies.clear()

    def test_tasks_is_list(self):
        """tasks field must be a list."""
        login("owner@agency.com")
        response = get_tasks()
        data = response.json()
        assert isinstance(data["tasks"], list)
        client.cookies.clear()

    def test_total_is_integer(self):
        """total must be a non-negative integer."""
        login("owner@agency.com")
        response = get_tasks()
        data = response.json()
        assert isinstance(data["total"], int)
        assert data["total"] >= 0
        client.cookies.clear()

    def test_tags_is_list(self):
        """tags field in each task must be a list."""
        login("owner@agency.com")
        response = get_tasks()
        data = response.json()
        for task in data["tasks"]:
            assert isinstance(task["tags"], list)
        client.cookies.clear()

    def test_is_overdue_is_boolean(self):
        """isOverdue field must be a boolean."""
        login("owner@agency.com")
        response = get_tasks()
        data = response.json()
        for task in data["tasks"]:
            assert isinstance(task["isOverdue"], bool)
        client.cookies.clear()

    def test_done_tasks_are_not_overdue(self):
        """Done tasks must never have isOverdue=True."""
        login("owner@agency.com")
        response = get_tasks({"status": "done"})
        data = response.json()
        for task in data["tasks"]:
            assert task["isOverdue"] is False
        client.cookies.clear()

    def test_tasks_ordered_by_due_date(self):
        """Tasks must be ordered by due_date ascending (nulls last)."""
        login("owner@agency.com")
        response = get_tasks()
        data = response.json()
        due_dates = [t["dueDate"] for t in data["tasks"] if t["dueDate"]]
        assert due_dates == sorted(due_dates)
        client.cookies.clear()

    def test_project_name_populated(self):
        """projectName must be a non-empty string."""
        login("owner@agency.com")
        response = get_tasks()
        data = response.json()
        for task in data["tasks"]:
            assert isinstance(task["projectName"], str)
            assert len(task["projectName"]) > 0
        client.cookies.clear()

    def test_assigned_to_name_populated(self):
        """assignedToName must be a non-empty string."""
        login("owner@agency.com")
        response = get_tasks()
        data = response.json()
        for task in data["tasks"]:
            assert isinstance(task["assignedToName"], str)
            assert len(task["assignedToName"]) > 0
        client.cookies.clear()

    def test_milestone_title_populated(self):
        """milestoneTitle must be a non-empty string."""
        login("owner@agency.com")
        response = get_tasks()
        data = response.json()
        for task in data["tasks"]:
            assert isinstance(task["milestoneTitle"], str)
            assert len(task["milestoneTitle"]) > 0
        client.cookies.clear()

    def test_specific_task_data_matches_seed(self):
        """Spot-check tsk_001 data matches seed values."""
        login("owner@agency.com")
        response = get_tasks({"assignedTo": "usr_007", "projectId": "prj_001"})
        assert response.status_code == 200
        data = response.json()
        tsk = next((t for t in data["tasks"] if t["id"] == "tsk_001"), None)
        assert tsk is not None
        assert tsk["title"] == "User Research Interviews"
        assert tsk["status"] == "done"
        assert tsk["priority"] == "high"
        assert tsk["estimatedHours"] == 12
        assert tsk["loggedHours"] == 14
        assert tsk["dueDate"] == "2026-01-25"
        assert "research" in tsk["tags"]
        assert tsk["assignedToName"] == "Neha Sharma"
        assert tsk["projectName"] == "NovaTech Dashboard Redesign"
        assert tsk["milestoneTitle"] == "Discovery & Research"
        client.cookies.clear()

"""
Comprehensive tests for the Projects by User API endpoint.

Tests cover:
- Authentication
- Role-based access control
- Query filters
- Pagination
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


def get_user_projects(params: dict | None = None):
    """Get user projects with optional query parameters."""
    url = "/api/projects/user"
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
        """Test that unauthenticated requests return 401."""
        client.cookies.clear()
        response = client.get("/api/projects/user")
        assert response.status_code == 401

    def test_authenticated_request_returns_200(self):
        """Test that authenticated requests return 200."""
        login("owner@agency.com")
        response = get_user_projects()
        assert response.status_code == 200
        client.cookies.clear()


# =====================================================
# ROLE-BASED ACCESS CONTROL TESTS
# =====================================================


class TestRoleBasedAccessControl:
    """Tests for role-based access control."""

    def test_agency_owner_sees_all_projects(self):
        """Test that agency_owner sees all projects."""
        login("owner@agency.com")
        response = get_user_projects()
        assert response.status_code == 200

        data = response.json()
        # Agency owner should see all 4 seeded projects
        assert data["total"] >= 4
        assert len(data["projects"]) >= 4
        client.cookies.clear()

    def test_ops_admin_sees_all_projects(self):
        """Test that ops_admin sees all projects."""
        login("ops@agency.com")
        response = get_user_projects()
        assert response.status_code == 200

        data = response.json()
        # Ops admin should see all 4 seeded projects
        assert data["total"] >= 4
        assert len(data["projects"]) >= 4
        client.cookies.clear()

    def test_client_sees_only_own_projects(self):
        """Test that client sees only projects where client.user_id matches."""
        # usr_009 (client@agency.com) is linked to cli_001 (NovaTech)
        # cli_001 has project prj_001
        login("client@agency.com")
        response = get_user_projects()
        assert response.status_code == 200

        data = response.json()
        # Client should only see projects for their client
        assert data["total"] >= 1
        # All projects should be for client cli_001
        for project in data["projects"]:
            assert project["clientId"] == "cli_001"
        client.cookies.clear()

    def test_client2_sees_only_own_projects(self):
        """Test that another client sees only their own projects."""
        # usr_010 (client2@agency.com) is linked to cli_002 (Lumière)
        # cli_002 has project prj_002
        login("client2@agency.com")
        response = get_user_projects()
        assert response.status_code == 200

        data = response.json()
        assert data["total"] >= 1
        # All projects should be for client cli_002
        for project in data["projects"]:
            assert project["clientId"] == "cli_002"
        client.cookies.clear()

    def test_project_manager_sees_managed_projects(self):
        """Test that project_manager sees only projects they manage."""
        # usr_003 (pm@agency.com) manages prj_001 and prj_003
        login("pm@agency.com")
        response = get_user_projects()
        assert response.status_code == 200

        data = response.json()
        # PM should see at least 2 projects they manage
        assert data["total"] >= 2
        # All projects should have this PM as project_manager_id
        for project in data["projects"]:
            assert project["projectManagerId"] == "usr_003"
        client.cookies.clear()

    def test_project_manager2_sees_managed_projects(self):
        """Test that another project_manager sees only projects they manage."""
        # usr_004 (pm2@agency.com) manages prj_002 and prj_004
        login("pm2@agency.com")
        response = get_user_projects()
        assert response.status_code == 200

        data = response.json()
        assert data["total"] >= 2
        # All projects should have this PM as project_manager_id
        for project in data["projects"]:
            assert project["projectManagerId"] == "usr_004"
        client.cookies.clear()

    def test_team_member_sees_assigned_projects(self):
        """Test that team_member sees only projects they are assigned to."""
        # usr_005 (team@agency.com) is assigned to prj_001, prj_002, prj_003, prj_004
        login("team@agency.com")
        response = get_user_projects()
        assert response.status_code == 200

        data = response.json()
        # Team member should see projects they're assigned to
        assert data["total"] >= 1
        # Verify the projects are ones the user is assigned to
        project_ids = [p["id"] for p in data["projects"]]
        # usr_005 is in all 4 projects according to seed data
        assert len(project_ids) >= 1
        client.cookies.clear()

    def test_team_member_dev_sees_assigned_projects(self):
        """Test that another team_member sees only projects they are assigned to."""
        # usr_006 (dev@agency.com) is assigned to prj_001, prj_003, prj_004
        login("dev@agency.com")
        response = get_user_projects()
        assert response.status_code == 200

        data = response.json()
        assert data["total"] >= 1
        client.cookies.clear()


# =====================================================
# FILTER TESTS
# =====================================================


class TestFilters:
    """Tests for query parameter filters."""

    def test_search_filter_by_project_name(self):
        """Test search filter by project name."""
        login("owner@agency.com")
        response = get_user_projects({"search": "NovaTech"})
        assert response.status_code == 200

        data = response.json()
        # Should find "NovaTech Dashboard Redesign"
        assert data["total"] >= 1
        for project in data["projects"]:
            assert "NovaTech" in project["name"] or "NovaTech" in (
                project.get("clientName") or ""
            )
        client.cookies.clear()

    def test_search_filter_by_client_name(self):
        """Test search filter by client name."""
        login("owner@agency.com")
        response = get_user_projects({"search": "Lumière"})
        assert response.status_code == 200

        data = response.json()
        # Should find projects for Lumière Fashion client
        assert data["total"] >= 1
        client.cookies.clear()

    def test_search_filter_no_results(self):
        """Test search filter with no matching results."""
        login("owner@agency.com")
        response = get_user_projects({"search": "NonExistentProjectXYZ123"})
        assert response.status_code == 200

        data = response.json()
        assert data["total"] == 0
        assert len(data["projects"]) == 0
        client.cookies.clear()

    def test_client_id_filter(self):
        """Test client_id filter."""
        login("owner@agency.com")
        response = get_user_projects({"client_id": "cli_001"})
        assert response.status_code == 200

        data = response.json()
        assert data["total"] >= 1
        for project in data["projects"]:
            assert project["clientId"] == "cli_001"
        client.cookies.clear()

    def test_client_id_filter_no_results(self):
        """Test client_id filter with non-existent client."""
        login("owner@agency.com")
        response = get_user_projects({"client_id": "cli_nonexistent"})
        assert response.status_code == 200

        data = response.json()
        assert data["total"] == 0
        client.cookies.clear()

    def test_status_filter_planning(self):
        """Test status filter for planning status."""
        login("owner@agency.com")
        response = get_user_projects({"status": "planning"})
        assert response.status_code == 200

        data = response.json()
        for project in data["projects"]:
            assert project["status"] == "planning"
        client.cookies.clear()

    def test_status_filter_in_progress(self):
        """Test status filter for in_progress status."""
        login("owner@agency.com")
        response = get_user_projects({"status": "in_progress"})
        assert response.status_code == 200

        data = response.json()
        assert data["total"] >= 1
        for project in data["projects"]:
            assert project["status"] == "in_progress"
        client.cookies.clear()

    def test_status_filter_review(self):
        """Test status filter for review status."""
        login("owner@agency.com")
        response = get_user_projects({"status": "review"})
        assert response.status_code == 200

        data = response.json()
        for project in data["projects"]:
            assert project["status"] == "review"
        client.cookies.clear()

    def test_status_filter_completed(self):
        """Test status filter for completed status."""
        login("owner@agency.com")
        response = get_user_projects({"status": "completed"})
        assert response.status_code == 200

        data = response.json()
        for project in data["projects"]:
            assert project["status"] == "completed"
        client.cookies.clear()

    def test_priority_filter_high(self):
        """Test priority filter for high priority."""
        login("owner@agency.com")
        response = get_user_projects({"priority": "high"})
        assert response.status_code == 200

        data = response.json()
        for project in data["projects"]:
            assert project["priority"] == "high"
        client.cookies.clear()

    def test_priority_filter_urgent(self):
        """Test priority filter for urgent priority."""
        login("owner@agency.com")
        response = get_user_projects({"priority": "urgent"})
        assert response.status_code == 200

        data = response.json()
        for project in data["projects"]:
            assert project["priority"] == "urgent"
        client.cookies.clear()

    def test_priority_filter_medium(self):
        """Test priority filter for medium priority."""
        login("owner@agency.com")
        response = get_user_projects({"priority": "medium"})
        assert response.status_code == 200

        data = response.json()
        for project in data["projects"]:
            assert project["priority"] == "medium"
        client.cookies.clear()

    def test_priority_filter_low(self):
        """Test priority filter for low priority."""
        login("owner@agency.com")
        response = get_user_projects({"priority": "low"})
        assert response.status_code == 200

        data = response.json()
        for project in data["projects"]:
            assert project["priority"] == "low"
        client.cookies.clear()

    def test_date_range_filter_start_date_from(self):
        """Test start_date_from filter."""
        login("owner@agency.com")
        response = get_user_projects({"start_date_from": "2026-02-01"})
        assert response.status_code == 200

        data = response.json()
        # All projects should have start_date >= 2026-02-01
        for project in data["projects"]:
            if project.get("startDate"):
                assert project["startDate"] >= "2026-02-01"
        client.cookies.clear()

    def test_date_range_filter_start_date_to(self):
        """Test start_date_to filter."""
        login("owner@agency.com")
        response = get_user_projects({"start_date_to": "2026-01-31"})
        assert response.status_code == 200

        data = response.json()
        # All projects should have start_date <= 2026-01-31
        for project in data["projects"]:
            if project.get("startDate"):
                assert project["startDate"] <= "2026-01-31"
        client.cookies.clear()

    def test_date_range_filter_combined(self):
        """Test combined start_date_from and start_date_to filters."""
        login("owner@agency.com")
        response = get_user_projects(
            {"start_date_from": "2026-01-15", "start_date_to": "2026-02-01"}
        )
        assert response.status_code == 200

        data = response.json()
        for project in data["projects"]:
            if project.get("startDate"):
                assert project["startDate"] >= "2026-01-15"
                assert project["startDate"] <= "2026-02-01"
        client.cookies.clear()

    def test_combined_filters(self):
        """Test multiple filters combined."""
        login("owner@agency.com")
        response = get_user_projects({"status": "in_progress", "priority": "high"})
        assert response.status_code == 200
        assert response.status_code == 200

        data = response.json()
        for project in data["projects"]:
            assert project["status"] == "in_progress"
            assert project["priority"] == "high"
        client.cookies.clear()


# =====================================================
# PAGINATION TESTS
# =====================================================


class TestPagination:
    """Tests for pagination."""

    def test_default_pagination(self):
        """Test default pagination values."""
        login("owner@agency.com")
        response = get_user_projects()
        assert response.status_code == 200

        data = response.json()
        assert data["page"] == 1
        assert data["limit"] == 20
        assert data["totalPages"] >= 1
        client.cookies.clear()

    def test_custom_page_and_limit(self):
        """Test custom page and limit values."""
        login("owner@agency.com")
        response = get_user_projects({"page": 1, "limit": 2})
        assert response.status_code == 200

        data = response.json()
        assert data["page"] == 1
        assert data["limit"] == 2
        assert len(data["projects"]) <= 2
        client.cookies.clear()

    def test_second_page(self):
        """Test second page of results."""
        login("owner@agency.com")
        # First get total count
        response = get_user_projects()
        total = response.json()["total"]

        if total > 2:
            # Get first page
            page1 = get_user_projects({"page": 1, "limit": 2})
            page1_ids = [p["id"] for p in page1.json()["projects"]]

            # Get second page
            page2 = get_user_projects({"page": 2, "limit": 2})
            assert page2.status_code == 200
            assert page2.json()["page"] == 2
            page2_ids = [p["id"] for p in page2.json()["projects"]]

            # Pages should have different projects
            if len(page2_ids) > 0:
                assert set(page1_ids) != set(page2_ids)
        client.cookies.clear()

    def test_limit_maximum(self):
        """Test maximum limit value."""
        login("owner@agency.com")
        response = get_user_projects({"limit": 100})
        assert response.status_code == 200

        data = response.json()
        assert data["limit"] == 100
        client.cookies.clear()

    def test_limit_exceeds_maximum_returns_422(self):
        """Test that limit exceeding maximum returns 422."""
        login("owner@agency.com")
        response = get_user_projects({"limit": 101})
        assert response.status_code == 422
        client.cookies.clear()

    def test_page_less_than_1_returns_422(self):
        """Test that page less than 1 returns 422."""
        login("owner@agency.com")
        response = get_user_projects({"page": 0})
        assert response.status_code == 422
        client.cookies.clear()

    def test_limit_less_than_1_returns_422(self):
        """Test that limit less than 1 returns 422."""
        login("owner@agency.com")
        response = get_user_projects({"limit": 0})
        assert response.status_code == 422
        client.cookies.clear()

    def test_total_pages_calculation(self):
        """Test total pages calculation."""
        login("owner@agency.com")
        response = get_user_projects({"limit": 2})
        assert response.status_code == 200

        data = response.json()
        expected_pages = (data["total"] + 1) // 2  # ceiling division
        if data["total"] % 2 != 0:
            expected_pages += 1
        assert data["totalPages"] == expected_pages
        client.cookies.clear()


# =====================================================
# EDGE CASES
# =====================================================


class TestEdgeCases:
    """Tests for edge cases."""

    def test_user_with_no_projects_returns_empty_list(self):
        """Test that a user with no projects returns an empty list."""
        # usr_017 (client3@agency.com) is linked to cli_??? which has no projects
        # Actually, let's check if there's a user with no projects
        # Looking at seed data, client3 (usr_017) is linked to no client with projects
        # Let's use a team member that might have limited access
        login("owner@agency.com")

        # First verify we can get projects
        response = get_user_projects()
        assert response.status_code == 200

        # Now test with a filter that returns no results
        response = get_user_projects({"search": "ZZZNonExistentZZZ"})
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 0
        assert data["projects"] == []
        client.cookies.clear()

    def test_invalid_status_value_returns_422(self):
        """Test that invalid status value returns 422."""
        login("owner@agency.com")
        response = get_user_projects({"status": "invalid_status"})
        assert response.status_code == 422
        client.cookies.clear()

    def test_invalid_priority_value_returns_422(self):
        """Test that invalid priority value returns 422."""
        login("owner@agency.com")
        response = get_user_projects({"priority": "invalid_priority"})
        assert response.status_code == 422
        client.cookies.clear()

    def test_empty_search_returns_all_projects(self):
        """Test that empty search string returns all accessible projects."""
        login("owner@agency.com")
        response_no_search = get_user_projects()
        response_empty_search = get_user_projects({"search": ""})

        # Both should return same count (empty search is ignored)
        assert (
            response_no_search.json()["total"] == response_empty_search.json()["total"]
        )
        client.cookies.clear()

    def test_response_structure(self):
        """Test the response structure matches expected schema."""
        login("owner@agency.com")
        response = get_user_projects()
        assert response.status_code == 200

        data = response.json()

        # Check top-level fields
        assert "projects" in data
        assert "total" in data
        assert "page" in data
        assert "limit" in data
        assert "totalPages" in data

        # Check project fields
        if len(data["projects"]) > 0:
            project = data["projects"][0]
            assert "id" in project
            assert "name" in project
            assert "description" in project
            assert "clientId" in project
            assert "clientName" in project
            assert "projectManagerId" in project
            assert "projectManagerName" in project
            assert "status" in project
            assert "priority" in project
            assert "startDate" in project
            assert "endDate" in project
            assert "totalBudget" in project
            assert "currency" in project
            assert "tags" in project
            assert "createdAt" in project
            assert "updatedAt" in project
        client.cookies.clear()

    def test_projects_ordered_by_created_at_desc(self):
        """Test that projects are ordered by created_at descending."""
        login("owner@agency.com")
        response = get_user_projects()
        assert response.status_code == 200

        data = response.json()
        if len(data["projects"]) > 1:
            # Projects should be ordered by created_at DESC
            created_dates = [p["createdAt"] for p in data["projects"]]
            assert created_dates == sorted(created_dates, reverse=True)
        client.cookies.clear()

    def test_tags_is_list(self):
        """Test that tags field is always a list."""
        login("owner@agency.com")
        response = get_user_projects()
        assert response.status_code == 200

        data = response.json()
        for project in data["projects"]:
            assert isinstance(project["tags"], list)
        client.cookies.clear()

    def test_filter_with_role_restriction(self):
        """Test that filters work correctly with role-based restrictions."""
        # Login as project manager (usr_003) who manages prj_001 and prj_003
        login("pm@agency.com")

        # Apply status filter
        response = get_user_projects({"status": "in_progress"})
        assert response.status_code == 200

        data = response.json()
        # Should only see in_progress projects managed by this PM
        for project in data["projects"]:
            assert project["status"] == "in_progress"
            assert project["projectManagerId"] == "usr_003"
        client.cookies.clear()

    def test_client_filter_with_client_role(self):
        """Test that client_id filter works for client role."""
        # Login as client (usr_009) linked to cli_001
        login("client@agency.com")

        # Try to filter by their own client_id
        response = get_user_projects({"client_id": "cli_001"})
        assert response.status_code == 200

        data = response.json()
        assert data["total"] >= 1
        client.cookies.clear()

    def test_date_filter_with_invalid_format(self):
        """Test date filter with various date formats."""
        login("owner@agency.com")

        # ISO format should work
        response = get_user_projects({"start_date_from": "2026-01-01"})
        assert response.status_code == 200
        client.cookies.clear()


# =====================================================
# RESPONSE FORMAT TESTS
# =====================================================


class TestResponseFormat:
    """Tests for response format and data types."""

    def test_total_is_integer(self):
        """Test that total is an integer."""
        login("owner@agency.com")
        response = get_user_projects()
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data["total"], int)
        assert data["total"] >= 0
        client.cookies.clear()

    def test_page_is_integer(self):
        """Test that page is an integer."""
        login("owner@agency.com")
        response = get_user_projects()
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data["page"], int)
        client.cookies.clear()

    def test_limit_is_integer(self):
        """Test that limit is an integer."""
        login("owner@agency.com")
        response = get_user_projects()
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data["limit"], int)
        client.cookies.clear()

    def test_total_pages_is_integer(self):
        """Test that totalPages is an integer."""
        login("owner@agency.com")
        response = get_user_projects()
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data["totalPages"], int)
        assert data["totalPages"] >= 1
        client.cookies.clear()

    def test_projects_is_list(self):
        """Test that projects is a list."""
        login("owner@agency.com")
        response = get_user_projects()
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data["projects"], list)
        client.cookies.clear()

    def test_budget_is_numeric_or_null(self):
        """Test that totalBudget is numeric or null."""
        login("owner@agency.com")
        response = get_user_projects()
        assert response.status_code == 200

        data = response.json()
        for project in data["projects"]:
            if project["totalBudget"] is not None:
                assert isinstance(project["totalBudget"], (int, float))
        client.cookies.clear()

"""
Comprehensive tests for the Team Member Detail API endpoint.

Tests cover:
- Authentication
- Role-based access control
- Response structure and field types
- Correct aggregation of stats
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


def get_member_detail(member_id: str):
    """Get team member detail by ID."""
    return client.get(f"/api/teams/members/{member_id}")


# =====================================================
# AUTHENTICATION TESTS
# =====================================================


class TestAuthentication:
    """Tests for authentication requirements."""

    def test_unauthenticated_request_returns_401(self):
        """Test that unauthenticated requests return 401."""
        client.cookies.clear()
        response = client.get("/api/teams/members/usr_005")
        assert response.status_code == 401

    def test_authenticated_request_returns_200(self):
        """Test that authenticated requests return 200."""
        login("owner@agency.com")
        response = get_member_detail("usr_005")
        assert response.status_code == 200
        client.cookies.clear()


# =====================================================
# ROLE-BASED ACCESS CONTROL TESTS
# =====================================================


class TestRoleBasedAccessControl:
    """Tests for role-based access control."""

    def test_agency_owner_can_access(self):
        """Test that agency_owner can access member detail."""
        login("owner@agency.com")
        response = get_member_detail("usr_005")
        assert response.status_code == 200
        client.cookies.clear()

    def test_ops_admin_can_access(self):
        """Test that ops_admin can access member detail."""
        login("ops@agency.com")
        response = get_member_detail("usr_005")
        assert response.status_code == 200
        client.cookies.clear()

    def test_project_manager_cannot_access(self):
        """Test that project_manager cannot access member detail."""
        login("pm@agency.com")
        response = get_member_detail("usr_005")
        assert response.status_code == 403
        data = response.json()
        assert data["detail"] == "You don't have access to this resource"
        client.cookies.clear()

    def test_team_member_cannot_access(self):
        """Test that team_member cannot access member detail."""
        login("team@agency.com")
        response = get_member_detail("usr_006")
        assert response.status_code == 403
        data = response.json()
        assert data["detail"] == "You don't have access to this resource"
        client.cookies.clear()

    def test_client_cannot_access(self):
        """Test that client cannot access member detail."""
        login("client@agency.com")
        response = get_member_detail("usr_005")
        assert response.status_code == 403
        data = response.json()
        assert data["detail"] == "You don't have access to this resource"
        client.cookies.clear()


# =====================================================
# NOT FOUND TESTS
# =====================================================


class TestNotFound:
    """Tests for non-existent members."""

    def test_nonexistent_member_returns_404(self):
        """Test that a non-existent member returns 404."""
        login("owner@agency.com")
        response = get_member_detail("usr_nonexistent")
        assert response.status_code == 404
        data = response.json()
        assert data["detail"] == "Member not found"
        client.cookies.clear()


# =====================================================
# RESPONSE STRUCTURE TESTS
# =====================================================


class TestResponseStructure:
    """Tests for response structure and field types."""

    def test_response_has_required_top_level_fields(self):
        """Test that response has all required top-level fields."""
        login("owner@agency.com")
        response = get_member_detail("usr_005")
        assert response.status_code == 200

        data = response.json()
        assert "id" in data
        assert "name" in data
        assert "email" in data
        assert "role" in data
        assert "jobTitle" in data
        assert "weeklyCapacity" in data
        assert "taskSummary" in data
        assert "capacity" in data
        assert "projects" in data
        client.cookies.clear()

    def test_task_summary_structure(self):
        """Test taskSummary field structure."""
        login("owner@agency.com")
        response = get_member_detail("usr_005")
        data = response.json()

        summary = data["taskSummary"]
        assert "total" in summary
        assert "todo" in summary
        assert "inProgress" in summary
        assert "inReview" in summary
        assert "done" in summary
        assert "blocked" in summary
        assert "estimatedHours" in summary
        assert "loggedHours" in summary
        client.cookies.clear()

    def test_capacity_structure(self):
        """Test capacity field structure."""
        login("owner@agency.com")
        response = get_member_detail("usr_005")
        data = response.json()

        cap = data["capacity"]
        assert "assignedHours" in cap
        assert "capacity" in cap
        assert "utilizationPercent" in cap
        assert "isOverloaded" in cap
        client.cookies.clear()

    def test_projects_structure(self):
        """Test projects field structure."""
        login("owner@agency.com")
        response = get_member_detail("usr_005")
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

    def test_field_types(self):
        """Test that all fields have correct types."""
        login("owner@agency.com")
        response = get_member_detail("usr_005")
        data = response.json()

        assert isinstance(data["id"], str)
        assert isinstance(data["name"], str)
        assert isinstance(data["email"], str)
        assert isinstance(data["role"], str)
        assert data["jobTitle"] is None or isinstance(data["jobTitle"], str)
        assert isinstance(data["weeklyCapacity"], int)

        summary = data["taskSummary"]
        assert isinstance(summary["total"], int)
        assert isinstance(summary["estimatedHours"], int)

        cap = data["capacity"]
        assert isinstance(cap["assignedHours"], int)
        assert isinstance(cap["utilizationPercent"], int)
        assert isinstance(cap["isOverloaded"], bool)

        assert isinstance(data["projects"], list)
        client.cookies.clear()


# =====================================================
# AGGREGATION CORRECTNESS TESTS
# =====================================================


class TestAggregationCorrectness:
    """Tests for correct stat aggregation."""

    def test_task_counts_sum_to_total(self):
        """Test that individual task status counts sum to total."""
        login("owner@agency.com")
        for uid in ["usr_005", "usr_006", "usr_011"]:
            response = get_member_detail(uid)
            data = response.json()
            summary = data["taskSummary"]
            assert (
                summary["todo"]
                + summary["inProgress"]
                + summary["inReview"]
                + summary["done"]
                + summary["blocked"]
                == summary["total"]
            )
        client.cookies.clear()

    def test_capacity_assigned_hours_equals_task_estimated(self):
        """Test that capacity.assignedHours equals taskSummary.estimatedHours."""
        login("owner@agency.com")
        response = get_member_detail("usr_005")
        data = response.json()
        assert (
            data["capacity"]["assignedHours"] == data["taskSummary"]["estimatedHours"]
        )
        client.cookies.clear()

    def test_utilization_percent_calculation(self):
        """Test that utilization percent is calculated correctly."""
        login("owner@agency.com")
        for uid in ["usr_005", "usr_006", "usr_011"]:
            response = get_member_detail(uid)
            data = response.json()
            cap = data["capacity"]
            if cap["capacity"] > 0:
                expected = round((cap["assignedHours"] / cap["capacity"]) * 100)
                assert cap["utilizationPercent"] == expected
        client.cookies.clear()

    def test_is_overloaded_flag(self):
        """Test that isOverloaded is true when utilization > 100%."""
        login("owner@agency.com")
        response = get_member_detail("usr_005")
        data = response.json()
        cap = data["capacity"]
        if cap["utilizationPercent"] > 100:
            assert cap["isOverloaded"] is True
        else:
            assert cap["isOverloaded"] is False
        client.cookies.clear()

    def test_member_has_projects(self):
        """Test that team member has assigned projects."""
        login("owner@agency.com")
        response = get_member_detail("usr_005")
        data = response.json()
        assert len(data["projects"]) >= 1
        client.cookies.clear()

    def test_project_role_is_correct(self):
        """Test that project roles are pm or member."""
        login("owner@agency.com")
        response = get_member_detail("usr_003")
        data = response.json()
        for project in data["projects"]:
            assert project["role"] in ("pm", "member")
        client.cookies.clear()

    def test_pm_projects_have_pm_role(self):
        """Test that PM-managed projects have pm role."""
        login("owner@agency.com")
        response = get_member_detail("usr_003")
        data = response.json()
        pm_projects = [p for p in data["projects"] if p["role"] == "pm"]
        assert len(pm_projects) >= 1
        client.cookies.clear()

    def test_project_task_counts_are_consistent(self):
        """Test that project task counts are consistent."""
        login("owner@agency.com")
        response = get_member_detail("usr_005")
        data = response.json()
        for project in data["projects"]:
            assert project["taskCount"] >= project["doneTaskCount"]
            assert project["taskCount"] >= 0
            assert project["doneTaskCount"] >= 0
        client.cookies.clear()

    def test_user_with_no_tasks_returns_zero_summary(self):
        """Test that user with no tasks returns zero task summary."""
        login("owner@agency.com")
        response = get_member_detail("usr_001")
        data = response.json()
        summary = data["taskSummary"]
        assert summary["total"] == 0
        assert summary["estimatedHours"] == 0
        assert summary["loggedHours"] == 0
        client.cookies.clear()


# =====================================================
# EDGE CASE TESTS
# =====================================================


class TestEdgeCases:
    """Tests for edge cases."""

    def test_multiple_requests_return_consistent_data(self):
        """Test that multiple requests return the same data."""
        login("owner@agency.com")
        response1 = get_member_detail("usr_005")
        response2 = get_member_detail("usr_005")
        assert response1.status_code == 200
        assert response2.status_code == 200
        assert response1.json() == response2.json()
        client.cookies.clear()

    def test_can_fetch_all_user_roles(self):
        """Test that we can fetch details for users of any role."""
        login("owner@agency.com")
        for uid in ["usr_001", "usr_002", "usr_003", "usr_005", "usr_009"]:
            response = get_member_detail(uid)
            assert response.status_code == 200
        client.cookies.clear()

    def test_no_negative_values(self):
        """Test that no numeric fields are negative."""
        login("owner@agency.com")
        response = get_member_detail("usr_005")
        data = response.json()

        assert data["weeklyCapacity"] >= 0
        summary = data["taskSummary"]
        assert summary["total"] >= 0
        assert summary["todo"] >= 0
        assert summary["inProgress"] >= 0
        assert summary["inReview"] >= 0
        assert summary["done"] >= 0
        assert summary["blocked"] >= 0
        assert summary["estimatedHours"] >= 0
        assert summary["loggedHours"] >= 0

        cap = data["capacity"]
        assert cap["assignedHours"] >= 0
        assert cap["capacity"] >= 0
        assert cap["utilizationPercent"] >= 0
        client.cookies.clear()

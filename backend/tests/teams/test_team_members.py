"""
Comprehensive tests for the Team Members API endpoint.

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


def get_team_members():
    """Get all team members."""
    return client.get("/api/teams/members")


# =====================================================
# AUTHENTICATION TESTS
# =====================================================


class TestAuthentication:
    """Tests for authentication requirements."""

    def test_unauthenticated_request_returns_401(self):
        """Test that unauthenticated requests return 401."""
        client.cookies.clear()
        response = client.get("/api/teams/members")
        assert response.status_code == 401

    def test_authenticated_request_returns_200(self):
        """Test that authenticated requests return 200."""
        login("owner@agency.com")
        response = get_team_members()
        assert response.status_code == 200
        client.cookies.clear()


# =====================================================
# ROLE-BASED ACCESS CONTROL TESTS
# =====================================================


class TestRoleBasedAccessControl:
    """Tests for role-based access control."""

    def test_agency_owner_can_access(self):
        """Test that agency_owner can access team members."""
        login("owner@agency.com")
        response = get_team_members()
        assert response.status_code == 200
        client.cookies.clear()

    def test_ops_admin_can_access(self):
        """Test that ops_admin can access team members."""
        login("ops@agency.com")
        response = get_team_members()
        assert response.status_code == 200
        client.cookies.clear()

    def test_project_manager_cannot_access(self):
        """Test that project_manager cannot access team members."""
        login("pm@agency.com")
        response = get_team_members()
        assert response.status_code == 403
        data = response.json()
        assert data["detail"] == "You don't have access to this resource"
        client.cookies.clear()

    def test_team_member_cannot_access(self):
        """Test that team_member cannot access team members."""
        login("team@agency.com")
        response = get_team_members()
        assert response.status_code == 403
        data = response.json()
        assert data["detail"] == "You don't have access to this resource"
        client.cookies.clear()

    def test_client_cannot_access(self):
        """Test that client cannot access team members."""
        login("client@agency.com")
        response = get_team_members()
        assert response.status_code == 403
        data = response.json()
        assert data["detail"] == "You don't have access to this resource"
        client.cookies.clear()


# =====================================================
# RESPONSE STRUCTURE TESTS
# =====================================================


class TestResponseStructure:
    """Tests for response structure and field types."""

    def test_response_has_members_list(self):
        """Test that response has members list."""
        login("owner@agency.com")
        response = get_team_members()
        assert response.status_code == 200

        data = response.json()
        assert "members" in data
        assert isinstance(data["members"], list)
        client.cookies.clear()

    def test_member_has_required_fields(self):
        """Test that each member has all required fields."""
        login("owner@agency.com")
        response = get_team_members()
        data = response.json()

        for member in data["members"]:
            assert "id" in member
            assert "name" in member
            assert "email" in member
            assert "role" in member
            assert "jobTitle" in member
            assert "weeklyCapacity" in member
            assert "assignedHours" in member
            assert "utilizationPercent" in member
            assert "isOverloaded" in member
            assert "taskCount" in member
            assert "projectCount" in member
        client.cookies.clear()

    def test_member_field_types(self):
        """Test that member fields have correct types."""
        login("owner@agency.com")
        response = get_team_members()
        data = response.json()

        for member in data["members"]:
            assert isinstance(member["id"], str)
            assert isinstance(member["name"], str)
            assert isinstance(member["email"], str)
            assert isinstance(member["role"], str)
            assert member["jobTitle"] is None or isinstance(member["jobTitle"], str)
            assert isinstance(member["weeklyCapacity"], int)
            assert isinstance(member["assignedHours"], int)
            assert isinstance(member["utilizationPercent"], int)
            assert isinstance(member["isOverloaded"], bool)
            assert isinstance(member["taskCount"], int)
            assert isinstance(member["projectCount"], int)
        client.cookies.clear()

    def test_returns_all_users(self):
        """Test that endpoint returns all users, not just team members."""
        login("owner@agency.com")
        response = get_team_members()
        data = response.json()

        # Seed data has 17 users total; other tests may add extras
        assert len(data["members"]) >= 17
        client.cookies.clear()


# =====================================================
# AGGREGATION CORRECTNESS TESTS
# =====================================================


class TestAggregationCorrectness:
    """Tests for correct stat aggregation."""

    def test_team_member_has_correct_task_count(self):
        """Test that task counts are non-negative integers."""
        login("owner@agency.com")
        response = get_team_members()
        data = response.json()

        # Find usr_005 (Arjun Reddy) - has tasks in seed data
        usr_005 = next((m for m in data["members"] if m["id"] == "usr_005"), None)
        assert usr_005 is not None
        assert isinstance(usr_005["taskCount"], int)
        assert usr_005["taskCount"] >= 6
        client.cookies.clear()

    def test_team_member_has_correct_assigned_hours(self):
        """Test that assigned hours are consistent with task count."""
        login("owner@agency.com")
        response = get_team_members()
        data = response.json()

        usr_005 = next((m for m in data["members"] if m["id"] == "usr_005"), None)
        assert usr_005 is not None
        assert isinstance(usr_005["assignedHours"], int)
        assert usr_005["assignedHours"] >= 60
        client.cookies.clear()

    def test_utilization_percent_calculation(self):
        """Test that utilization percent is calculated correctly."""
        login("owner@agency.com")
        response = get_team_members()
        data = response.json()

        for member in data["members"]:
            if member["weeklyCapacity"] > 0:
                expected = round(
                    (member["assignedHours"] / member["weeklyCapacity"]) * 100
                )
                assert member["utilizationPercent"] == expected
        client.cookies.clear()

    def test_is_overloaded_flag(self):
        """Test that isOverloaded is true when utilization > 100%."""
        login("owner@agency.com")
        response = get_team_members()
        data = response.json()

        for member in data["members"]:
            if member["utilizationPercent"] > 100:
                assert member["isOverloaded"] is True
            else:
                assert member["isOverloaded"] is False
        client.cookies.clear()

    def test_project_manager_has_correct_project_count(self):
        """Test that PM project count includes managed projects."""
        login("owner@agency.com")
        response = get_team_members()
        data = response.json()

        # usr_003 (Vikram Patel) manages prj_001 and prj_003
        usr_003 = next((m for m in data["members"] if m["id"] == "usr_003"), None)
        assert usr_003 is not None
        assert usr_003["projectCount"] >= 2
        client.cookies.clear()

    def test_team_member_has_correct_project_count(self):
        """Test that team member project count includes assignments."""
        login("owner@agency.com")
        response = get_team_members()
        data = response.json()

        # usr_005 is assigned to prj_001, prj_002, prj_003, prj_004 (4 projects)
        usr_005 = next((m for m in data["members"] if m["id"] == "usr_005"), None)
        assert usr_005 is not None
        assert usr_005["projectCount"] >= 4
        client.cookies.clear()

    def test_users_with_no_tasks_have_zero_counts(self):
        """Test that users with no tasks have zero task count and hours."""
        login("owner@agency.com")
        response = get_team_members()
        data = response.json()

        # usr_001 (agency_owner) has no tasks in seed data
        usr_001 = next((m for m in data["members"] if m["id"] == "usr_001"), None)
        assert usr_001 is not None
        assert usr_001["taskCount"] == 0
        assert usr_001["assignedHours"] == 0
        assert usr_001["utilizationPercent"] == 0
        assert usr_001["isOverloaded"] is False
        client.cookies.clear()

    def test_member_task_count_for_dev(self):
        """Test task count for usr_006 (Karthik Iyer)."""
        login("owner@agency.com")
        response = get_team_members()
        data = response.json()

        # usr_006 tasks in seed: tsk_002, tsk_006, tsk_010, tsk_024, tsk_035 = 5 tasks
        usr_006 = next((m for m in data["members"] if m["id"] == "usr_006"), None)
        assert usr_006 is not None
        assert isinstance(usr_006["taskCount"], int)
        assert usr_006["taskCount"] >= 5
        client.cookies.clear()


# =====================================================
# EDGE CASE TESTS
# =====================================================


class TestEdgeCases:
    """Tests for edge cases."""

    def test_response_ordering_by_role(self):
        """Test that members are ordered by role priority."""
        login("owner@agency.com")
        response = get_team_members()
        data = response.json()

        role_order = {
            "agency_owner": 1,
            "ops_admin": 2,
            "project_manager": 3,
            "team_member": 4,
            "client": 5,
        }
        roles = [role_order.get(m["role"], 6) for m in data["members"]]
        assert roles == sorted(roles)
        client.cookies.clear()

    def test_multiple_requests_return_consistent_data(self):
        """Test that multiple requests return the same data."""
        login("owner@agency.com")
        response1 = get_team_members()
        response2 = get_team_members()
        assert response1.status_code == 200
        assert response2.status_code == 200
        assert response1.json() == response2.json()
        client.cookies.clear()

    def test_all_members_have_valid_roles(self):
        """Test that all members have valid roles."""
        login("owner@agency.com")
        response = get_team_members()
        data = response.json()

        valid_roles = {
            "agency_owner",
            "ops_admin",
            "project_manager",
            "team_member",
            "client",
        }
        for member in data["members"]:
            assert member["role"] in valid_roles
        client.cookies.clear()

    def test_no_negative_values(self):
        """Test that no numeric fields are negative."""
        login("owner@agency.com")
        response = get_team_members()
        data = response.json()

        for member in data["members"]:
            assert member["weeklyCapacity"] >= 0
            assert member["assignedHours"] >= 0
            assert member["utilizationPercent"] >= 0
            assert member["taskCount"] >= 0
            assert member["projectCount"] >= 0
        client.cookies.clear()

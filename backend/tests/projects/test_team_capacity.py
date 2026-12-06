"""
Comprehensive tests for the Project Team Capacity API endpoint.

Tests cover:
- Authentication
- Role-based access control
- Response structure and field types
- Correct calculation of utilization and overload
- Other projects listing
- Edge cases (non-existent project, no team members)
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


def get_team_capacity(project_id: str):
    """Get team capacity for a project by ID."""
    return client.get(f"/api/projects/{project_id}/team-capacity")


# =====================================================
# AUTHENTICATION TESTS
# =====================================================


class TestAuthentication:
    """Tests for authentication requirements."""

    def test_unauthenticated_request_returns_401(self):
        """Test that unauthenticated requests return 401."""
        client.cookies.clear()
        response = client.get("/api/projects/prj_001/team-capacity")
        assert response.status_code == 401

    def test_authenticated_request_returns_200(self):
        """Test that authenticated requests return 200."""
        login("owner@agency.com")
        response = get_team_capacity("prj_001")
        assert response.status_code == 200
        client.cookies.clear()


# =====================================================
# ROLE-BASED ACCESS CONTROL TESTS
# =====================================================


class TestRoleBasedAccessControl:
    """Tests for role-based access control."""

    def test_agency_owner_can_access_any_project(self):
        """Test that agency_owner can access any project."""
        login("owner@agency.com")
        for project_id in ["prj_001", "prj_002", "prj_003", "prj_004"]:
            response = get_team_capacity(project_id)
            assert response.status_code == 200
            assert "members" in response.json()
        client.cookies.clear()

    def test_ops_admin_can_access_any_project(self):
        """Test that ops_admin can access any project."""
        login("ops@agency.com")
        for project_id in ["prj_001", "prj_002", "prj_003", "prj_004"]:
            response = get_team_capacity(project_id)
            assert response.status_code == 200
        client.cookies.clear()

    def test_client_can_access_own_project(self):
        """Test that client can access projects linked to their client record."""
        login("client@agency.com")
        response = get_team_capacity("prj_001")
        assert response.status_code == 200
        client.cookies.clear()

    def test_client_cannot_access_other_client_project(self):
        """Test that client cannot access another client's project."""
        login("client@agency.com")
        response = get_team_capacity("prj_002")
        assert response.status_code == 403
        data = response.json()
        assert data["detail"] == "You don't have access to this project"
        client.cookies.clear()

    def test_project_manager_can_access_managed_project(self):
        """Test that PM can access projects they manage."""
        login("pm@agency.com")
        response = get_team_capacity("prj_001")
        assert response.status_code == 200
        response = get_team_capacity("prj_003")
        assert response.status_code == 200
        client.cookies.clear()

    def test_project_manager_cannot_access_unmanaged_project(self):
        """Test that PM cannot access projects they don't manage."""
        login("pm@agency.com")
        response = get_team_capacity("prj_002")
        assert response.status_code == 403
        data = response.json()
        assert data["detail"] == "You don't have access to this project"
        client.cookies.clear()

    def test_team_member_can_access_assigned_project(self):
        """Test that team member can access projects they are assigned to."""
        login("team@agency.com")
        for project_id in ["prj_001", "prj_002", "prj_003", "prj_004"]:
            response = get_team_capacity(project_id)
            assert response.status_code == 200
        client.cookies.clear()


# =====================================================
# RESPONSE STRUCTURE TESTS
# =====================================================


class TestResponseStructure:
    """Tests for response structure and field types."""

    def test_response_has_members_field(self):
        """Test that response has members field."""
        login("owner@agency.com")
        response = get_team_capacity("prj_001")
        assert response.status_code == 200
        data = response.json()
        assert "members" in data
        assert isinstance(data["members"], list)
        client.cookies.clear()

    def test_member_has_required_fields(self):
        """Test that each member has all required fields."""
        login("owner@agency.com")
        response = get_team_capacity("prj_001")
        data = response.json()
        assert len(data["members"]) > 0

        member = data["members"][0]
        assert "user" in member
        assert "assignedHours" in member
        assert "capacity" in member
        assert "utilizationPercent" in member
        assert "isOverloaded" in member
        assert "otherProjects" in member
        client.cookies.clear()

    def test_user_info_has_required_fields(self):
        """Test that user info has all required fields."""
        login("owner@agency.com")
        response = get_team_capacity("prj_001")
        data = response.json()
        member = data["members"][0]
        user = member["user"]

        assert "id" in user
        assert "name" in user
        assert "email" in user
        assert "role" in user
        assert "jobTitle" in user
        assert "weeklyCapacity" in user
        client.cookies.clear()

    def test_other_projects_structure(self):
        """Test that other projects have correct structure."""
        login("owner@agency.com")
        response = get_team_capacity("prj_001")
        data = response.json()

        for member in data["members"]:
            for op in member["otherProjects"]:
                assert "id" in op
                assert "name" in op
                assert isinstance(op["id"], str)
                assert isinstance(op["name"], str)
        client.cookies.clear()

    def test_assigned_hours_is_integer(self):
        """Test that assignedHours is an integer."""
        login("owner@agency.com")
        response = get_team_capacity("prj_001")
        data = response.json()
        for member in data["members"]:
            assert isinstance(member["assignedHours"], int)
        client.cookies.clear()

    def test_utilization_percent_is_integer(self):
        """Test that utilizationPercent is an integer."""
        login("owner@agency.com")
        response = get_team_capacity("prj_001")
        data = response.json()
        for member in data["members"]:
            assert isinstance(member["utilizationPercent"], int)
        client.cookies.clear()

    def test_is_overloaded_is_boolean(self):
        """Test that isOverloaded is a boolean."""
        login("owner@agency.com")
        response = get_team_capacity("prj_001")
        data = response.json()
        for member in data["members"]:
            assert isinstance(member["isOverloaded"], bool)
        client.cookies.clear()


# =====================================================
# DATA CORRECTNESS TESTS
# =====================================================


class TestDataCorrectness:
    """Tests for correct data calculation."""

    def test_prj_001_has_team_members(self):
        """Test prj_001 has team members from seed data."""
        login("owner@agency.com")
        response = get_team_capacity("prj_001")
        data = response.json()
        # prj_001 has 6 team members: usr_005, usr_006, usr_007, usr_011, usr_014, usr_016
        assert len(data["members"]) == 6
        client.cookies.clear()

    def test_prj_001_member_ids(self):
        """Test prj_001 has correct team member IDs."""
        login("owner@agency.com")
        response = get_team_capacity("prj_001")
        data = response.json()
        member_ids = {m["user"]["id"] for m in data["members"]}
        expected_ids = {
            "usr_005",
            "usr_006",
            "usr_007",
            "usr_011",
            "usr_014",
            "usr_016",
        }
        assert member_ids == expected_ids
        client.cookies.clear()

    def test_prj_001_usr_007_assigned_hours(self):
        """Test usr_007 has correct assigned hours on prj_001."""
        login("owner@agency.com")
        response = get_team_capacity("prj_001")
        data = response.json()
        usr_007 = next(m for m in data["members"] if m["user"]["id"] == "usr_007")
        # usr_007 has tsk_001 (12h) on prj_001
        assert usr_007["assignedHours"] == 12
        client.cookies.clear()

    def test_prj_001_usr_006_assigned_hours(self):
        """Test usr_006 has correct assigned hours on prj_001."""
        login("owner@agency.com")
        response = get_team_capacity("prj_001")
        data = response.json()
        usr_006 = next(m for m in data["members"] if m["user"]["id"] == "usr_006")
        # usr_006 has tsk_002 (8h), tsk_006 (14h), tsk_010 (12h) on prj_001 = 34h
        assert usr_006["assignedHours"] == 34
        client.cookies.clear()

    def test_prj_001_usr_011_assigned_hours(self):
        """Test usr_011 has correct assigned hours on prj_001."""
        login("owner@agency.com")
        response = get_team_capacity("prj_001")
        data = response.json()
        usr_011 = next(m for m in data["members"] if m["user"]["id"] == "usr_011")
        # usr_011 has tsk_003 (14h), tsk_004 (14h), tsk_009 (8h) on prj_001 = 36h
        assert usr_011["assignedHours"] == 36
        client.cookies.clear()

    def test_prj_001_usr_005_assigned_hours(self):
        """Test usr_005 has correct assigned hours on prj_001."""
        login("owner@agency.com")
        response = get_team_capacity("prj_001")
        data = response.json()
        usr_005 = next(m for m in data["members"] if m["user"]["id"] == "usr_005")
        # usr_005 has tsk_005 (12h) on prj_001
        assert usr_005["assignedHours"] == 12
        client.cookies.clear()

    def test_utilization_calculation(self):
        """Test utilization percent is calculated correctly."""
        login("owner@agency.com")
        response = get_team_capacity("prj_001")
        data = response.json()

        for member in data["members"]:
            capacity = member["capacity"]
            assigned = member["assignedHours"]
            if capacity > 0:
                expected_util = round((assigned / capacity) * 100)
                assert member["utilizationPercent"] == expected_util
            else:
                assert member["utilizationPercent"] == 0
        client.cookies.clear()

    def test_overloaded_flag(self):
        """Test isOverloaded is True when assignedHours > capacity."""
        login("owner@agency.com")
        response = get_team_capacity("prj_001")
        data = response.json()

        for member in data["members"]:
            expected_overloaded = member["assignedHours"] > member["capacity"]
            assert member["isOverloaded"] == expected_overloaded
        client.cookies.clear()

    def test_other_projects_for_multi_project_member(self):
        """Test that members on multiple projects have otherProjects listed."""
        login("owner@agency.com")
        response = get_team_capacity("prj_001")
        data = response.json()

        # usr_005 is on all 4 projects, so should have 3 other projects when viewing prj_001
        usr_005 = next(m for m in data["members"] if m["user"]["id"] == "usr_005")
        other_project_ids = {op["id"] for op in usr_005["otherProjects"]}
        assert "prj_002" in other_project_ids
        assert "prj_003" in other_project_ids
        assert "prj_004" in other_project_ids
        assert "prj_001" not in other_project_ids
        client.cookies.clear()

    def test_other_projects_excludes_current_project(self):
        """Test that otherProjects does not include the current project."""
        login("owner@agency.com")
        for project_id in ["prj_001", "prj_002", "prj_003", "prj_004"]:
            response = get_team_capacity(project_id)
            data = response.json()
            for member in data["members"]:
                other_ids = [op["id"] for op in member["otherProjects"]]
                assert project_id not in other_ids
        client.cookies.clear()

    def test_capacity_matches_weekly_capacity(self):
        """Test that capacity equals user's weekly_capacity."""
        login("owner@agency.com")
        response = get_team_capacity("prj_001")
        data = response.json()

        for member in data["members"]:
            assert member["capacity"] == member["user"]["weeklyCapacity"]
        client.cookies.clear()

    def test_all_members_have_capacity_48(self):
        """Test all seed users have weekly_capacity of 48."""
        login("owner@agency.com")
        response = get_team_capacity("prj_001")
        data = response.json()

        for member in data["members"]:
            assert member["capacity"] == 48
        client.cookies.clear()


# =====================================================
# EDGE CASE TESTS
# =====================================================


class TestEdgeCases:
    """Tests for edge cases."""

    def test_nonexistent_project_returns_404(self):
        """Test that a non-existent project returns 404."""
        login("owner@agency.com")
        response = get_team_capacity("prj_nonexistent")
        assert response.status_code == 404
        data = response.json()
        assert data["detail"] == "Project not found"
        client.cookies.clear()

    def test_client_access_returns_403_not_404(self):
        """Test that inaccessible projects return 403 for clients."""
        login("client@agency.com")
        response = get_team_capacity("prj_004")
        assert response.status_code == 403
        data = response.json()
        assert data["detail"] == "You don't have access to this project"
        client.cookies.clear()

    def test_multiple_requests_return_consistent_data(self):
        """Test that multiple requests return the same data."""
        login("owner@agency.com")
        response1 = get_team_capacity("prj_001")
        response2 = get_team_capacity("prj_001")
        assert response1.status_code == 200
        assert response2.status_code == 200
        assert response1.json() == response2.json()
        client.cookies.clear()

    def test_prj_004_has_correct_team_size(self):
        """Test prj_004 has correct team member count."""
        login("owner@agency.com")
        response = get_team_capacity("prj_004")
        data = response.json()
        # prj_004 has 8 team members: usr_005, usr_006, usr_007, usr_008, usr_011, usr_013, usr_015, usr_016
        assert len(data["members"]) == 8
        client.cookies.clear()

    def test_member_with_no_tasks_has_zero_assigned_hours(self):
        """Test that a team member with no tasks has 0 assigned hours."""
        login("owner@agency.com")
        response = get_team_capacity("prj_002")
        data = response.json()

        # usr_014 is NOT on prj_002 team, so let's check usr_008 on prj_001
        # usr_008 is on prj_002 and prj_004 but NOT on prj_001 or prj_003
        # Actually let's check usr_016 on prj_002 - usr_016 is on prj_001, prj_003, prj_004 but NOT prj_002
        # Let's find someone on the team with no tasks on a specific project
        # usr_015 is on prj_002 and prj_004. On prj_002: tsk_011(10h), tsk_012(8h), tsk_020(8h)
        # usr_013 is on prj_002 and prj_004. On prj_002: tsk_016(14h), tsk_019(10h)
        # Actually all team members on prj_002 have tasks. Let's check prj_003 instead.
        # prj_003 team: usr_005, usr_006, usr_011, usr_014, usr_016
        # usr_016 is on prj_003 but has no tasks there (tsk_007 is prj_001, tsk_030 is prj_004)
        response = get_team_capacity("prj_003")
        data = response.json()
        usr_016 = next(
            (m for m in data["members"] if m["user"]["id"] == "usr_016"), None
        )
        if usr_016:
            assert usr_016["assignedHours"] == 0
            assert usr_016["utilizationPercent"] == 0
            assert usr_016["isOverloaded"] == False
        client.cookies.clear()

    def test_members_sorted_by_name(self):
        """Test that members are sorted by name."""
        login("owner@agency.com")
        response = get_team_capacity("prj_001")
        data = response.json()
        names = [m["user"]["name"] for m in data["members"]]
        assert names == sorted(names)
        client.cookies.clear()

    def test_other_projects_have_correct_names(self):
        """Test that other project names are correct."""
        login("owner@agency.com")
        response = get_team_capacity("prj_001")
        data = response.json()

        usr_005 = next(m for m in data["members"] if m["user"]["id"] == "usr_005")
        other_projects_by_id = {op["id"]: op["name"] for op in usr_005["otherProjects"]}

        # Verify project names from seed data
        assert other_projects_by_id.get("prj_002") == "Lumière Spring Campaign"
        assert other_projects_by_id.get("prj_003") == "FoodieApp Mobile Design"
        assert other_projects_by_id.get("prj_004") == "FitPulse App Launch"
        client.cookies.clear()

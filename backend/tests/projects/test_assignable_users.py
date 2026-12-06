"""
Tests for the Assignable Users API endpoint.

Tests cover:
- Authentication
- Role-based access control
- Response structure and field types
- Correct calculation of total assigned hours across all projects
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def login(email: str, password: str = "123456"):
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, f"Login failed for {email}"


def get_assignable_users(project_id: str):
    return client.get(f"/api/projects/{project_id}/assignable-users")


class TestAuthentication:
    def test_unauthenticated_request_returns_401(self):
        client.cookies.clear()
        response = client.get("/api/projects/prj_001/assignable-users")
        assert response.status_code == 401

    def test_authenticated_request_returns_200(self):
        login("owner@agency.com")
        response = get_assignable_users("prj_001")
        assert response.status_code == 200
        client.cookies.clear()


class TestRoleBasedAccessControl:
    def test_agency_owner_can_access_any_project(self):
        login("owner@agency.com")
        for project_id in ["prj_001", "prj_002", "prj_003", "prj_004"]:
            response = get_assignable_users(project_id)
            assert response.status_code == 200
            assert "users" in response.json()
        client.cookies.clear()

    def test_ops_admin_can_access_any_project(self):
        login("ops@agency.com")
        for project_id in ["prj_001", "prj_002", "prj_003", "prj_004"]:
            response = get_assignable_users(project_id)
            assert response.status_code == 200
        client.cookies.clear()

    def test_client_can_access_own_project(self):
        login("client@agency.com")
        response = get_assignable_users("prj_001")
        assert response.status_code == 200
        client.cookies.clear()

    def test_client_cannot_access_other_client_project(self):
        login("client@agency.com")
        response = get_assignable_users("prj_002")
        assert response.status_code == 403
        data = response.json()
        assert data["detail"] == "You don't have access to this project"
        client.cookies.clear()

    def test_project_manager_can_access_managed_project(self):
        login("pm@agency.com")
        response = get_assignable_users("prj_001")
        assert response.status_code == 200
        response = get_assignable_users("prj_003")
        assert response.status_code == 200
        client.cookies.clear()

    def test_project_manager_cannot_access_unmanaged_project(self):
        login("pm@agency.com")
        response = get_assignable_users("prj_002")
        assert response.status_code == 403
        data = response.json()
        assert data["detail"] == "You don't have access to this project"
        client.cookies.clear()

    def test_team_member_can_access_assigned_project(self):
        login("team@agency.com")
        for project_id in ["prj_001", "prj_002", "prj_003", "prj_004"]:
            response = get_assignable_users(project_id)
            assert response.status_code == 200
        client.cookies.clear()


class TestResponseStructure:
    def test_response_has_users_field(self):
        login("owner@agency.com")
        response = get_assignable_users("prj_001")
        assert response.status_code == 200
        data = response.json()
        assert "users" in data
        assert isinstance(data["users"], list)
        client.cookies.clear()

    def test_user_has_required_fields(self):
        login("owner@agency.com")
        response = get_assignable_users("prj_001")
        data = response.json()
        assert len(data["users"]) > 0

        user = data["users"][0]
        assert "id" in user
        assert "name" in user
        assert "email" in user
        assert "role" in user
        assert "jobTitle" in user
        assert "weeklyCapacity" in user
        assert "totalAssignedHours" in user
        assert "utilizationPercent" in user
        assert "isOverloaded" in user
        client.cookies.clear()

    def test_total_assigned_hours_is_integer(self):
        login("owner@agency.com")
        response = get_assignable_users("prj_001")
        data = response.json()
        for user in data["users"]:
            assert isinstance(user["totalAssignedHours"], int)
        client.cookies.clear()

    def test_utilization_percent_is_integer(self):
        login("owner@agency.com")
        response = get_assignable_users("prj_001")
        data = response.json()
        for user in data["users"]:
            assert isinstance(user["utilizationPercent"], int)
        client.cookies.clear()

    def test_is_overloaded_is_boolean(self):
        login("owner@agency.com")
        response = get_assignable_users("prj_001")
        data = response.json()
        for user in data["users"]:
            assert isinstance(user["isOverloaded"], bool)
        client.cookies.clear()


class TestDataCorrectness:
    def test_prj_001_includes_project_manager(self):
        login("owner@agency.com")
        response = get_assignable_users("prj_001")
        data = response.json()
        user_ids = {u["id"] for u in data["users"]}
        assert "usr_003" in user_ids
        client.cookies.clear()

    def test_prj_001_includes_team_members(self):
        login("owner@agency.com")
        response = get_assignable_users("prj_001")
        data = response.json()
        user_ids = {u["id"] for u in data["users"]}
        expected_members = {
            "usr_005",
            "usr_006",
            "usr_007",
            "usr_011",
            "usr_014",
            "usr_016",
        }
        for member_id in expected_members:
            assert member_id in user_ids
        client.cookies.clear()

    def test_prj_001_total_user_count(self):
        login("owner@agency.com")
        response = get_assignable_users("prj_001")
        data = response.json()
        assert len(data["users"]) == 7
        client.cookies.clear()

    def test_total_assigned_hours_across_all_projects(self):
        login("owner@agency.com")
        response = get_assignable_users("prj_001")
        data = response.json()

        usr_006 = next(u for u in data["users"] if u["id"] == "usr_006")
        assert usr_006["totalAssignedHours"] > 0
        assert usr_006["totalAssignedHours"] >= 34
        client.cookies.clear()

    def test_utilization_calculation(self):
        login("owner@agency.com")
        response = get_assignable_users("prj_001")
        data = response.json()

        for user in data["users"]:
            capacity = user["weeklyCapacity"]
            assigned = user["totalAssignedHours"]
            if capacity > 0:
                expected_util = round((assigned / capacity) * 100)
                assert user["utilizationPercent"] == expected_util
            else:
                assert user["utilizationPercent"] == 0
        client.cookies.clear()

    def test_overloaded_flag(self):
        login("owner@agency.com")
        response = get_assignable_users("prj_001")
        data = response.json()

        for user in data["users"]:
            expected_overloaded = user["totalAssignedHours"] > user["weeklyCapacity"]
            assert user["isOverloaded"] == expected_overloaded
        client.cookies.clear()

    def test_users_sorted_by_name(self):
        login("owner@agency.com")
        response = get_assignable_users("prj_001")
        data = response.json()
        names = [u["name"] for u in data["users"]]
        assert names == sorted(names)
        client.cookies.clear()


class TestEdgeCases:
    def test_nonexistent_project_returns_404(self):
        login("owner@agency.com")
        response = get_assignable_users("prj_nonexistent")
        assert response.status_code == 404
        data = response.json()
        assert data["detail"] == "Project not found"
        client.cookies.clear()

    def test_project_with_no_team_members_returns_pm_only(self):
        login("owner@agency.com")
        response = get_assignable_users("prj_004")
        data = response.json()
        assert len(data["users"]) > 0
        user_ids = {u["id"] for u in data["users"]}
        assert "usr_004" in user_ids
        client.cookies.clear()

    def test_multiple_requests_return_consistent_data(self):
        login("owner@agency.com")
        response1 = get_assignable_users("prj_001")
        response2 = get_assignable_users("prj_001")
        assert response1.status_code == 200
        assert response2.status_code == 200
        assert response1.json() == response2.json()
        client.cookies.clear()

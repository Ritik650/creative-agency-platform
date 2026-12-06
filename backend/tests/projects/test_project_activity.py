"""
Tests for GET /api/projects/{projectId}/activity.

Tests cover:
- Authentication (401)
- 404 for missing project
- Role-based access control (all 5 roles)
- Response structure: activities array with required fields
- Activities ordered by timestamp descending
- User name resolution
- Seed data verification for specific projects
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


def get_project_activity(project_id: str):
    return client.get(f"/api/projects/{project_id}/activity")


# =====================================================
# AUTHENTICATION
# =====================================================


class TestAuthentication:
    def test_unauthenticated_returns_401(self):
        client.cookies.clear()
        response = get_project_activity("prj_001")
        assert response.status_code == 401

    def test_authenticated_owner_returns_200(self):
        login("owner@agency.com")
        response = get_project_activity("prj_001")
        assert response.status_code == 200
        client.cookies.clear()


# =====================================================
# 404
# =====================================================


class TestNotFound:
    def test_nonexistent_project_returns_404(self):
        login("owner@agency.com")
        response = get_project_activity("prj_nonexistent")
        assert response.status_code == 404
        assert response.json()["detail"] == "Project not found"
        client.cookies.clear()


# =====================================================
# ROLE-BASED ACCESS CONTROL
# =====================================================


class TestRoleBasedAccessControl:
    def test_agency_owner_can_access_any_project(self):
        login("owner@agency.com")
        assert get_project_activity("prj_001").status_code == 200
        assert get_project_activity("prj_002").status_code == 200
        assert get_project_activity("prj_003").status_code == 200
        assert get_project_activity("prj_004").status_code == 200
        client.cookies.clear()

    def test_ops_admin_can_access_any_project(self):
        login("ops@agency.com")
        assert get_project_activity("prj_001").status_code == 200
        assert get_project_activity("prj_004").status_code == 200
        client.cookies.clear()

    def test_project_manager_can_access_managed_project(self):
        """pm@agency.com (usr_003) manages prj_001 and prj_003."""
        login("pm@agency.com")
        assert get_project_activity("prj_001").status_code == 200
        assert get_project_activity("prj_003").status_code == 200
        client.cookies.clear()

    def test_project_manager_cannot_access_unmanaged_project(self):
        """pm@agency.com does NOT manage prj_002 or prj_004."""
        login("pm@agency.com")
        response = get_project_activity("prj_002")
        assert response.status_code == 403
        assert "access" in response.json()["detail"].lower()
        client.cookies.clear()

    def test_project_manager2_can_access_own_projects(self):
        """pm2@agency.com (usr_004) manages prj_002 and prj_004."""
        login("pm2@agency.com")
        assert get_project_activity("prj_002").status_code == 200
        assert get_project_activity("prj_004").status_code == 200
        client.cookies.clear()

    def test_project_manager2_cannot_access_other_projects(self):
        login("pm2@agency.com")
        response = get_project_activity("prj_001")
        assert response.status_code == 403
        client.cookies.clear()

    def test_team_member_can_access_own_project(self):
        """copy@agency.com (usr_007) is a member of prj_001."""
        login("copy@agency.com")
        assert get_project_activity("prj_001").status_code == 200
        client.cookies.clear()

    def test_team_member_cannot_access_other_project(self):
        """copy@agency.com (usr_007) is NOT a member of prj_003."""
        login("copy@agency.com")
        response = get_project_activity("prj_003")
        assert response.status_code == 403
        client.cookies.clear()

    def test_client_can_access_own_project(self):
        """client@agency.com (usr_009) -> cli_001 -> prj_001."""
        login("client@agency.com")
        response = get_project_activity("prj_001")
        assert response.status_code == 200
        client.cookies.clear()

    def test_client_cannot_access_other_project(self):
        """client@agency.com is NOT linked to prj_002."""
        login("client@agency.com")
        response = get_project_activity("prj_002")
        assert response.status_code == 403
        client.cookies.clear()


# =====================================================
# RESPONSE STRUCTURE
# =====================================================


class TestResponseStructure:
    def test_response_has_activities_key(self):
        login("owner@agency.com")
        data = get_project_activity("prj_001").json()
        assert "activities" in data
        assert isinstance(data["activities"], list)
        client.cookies.clear()

    def test_activity_item_has_required_fields(self):
        """Each activity must include all expected fields."""
        login("owner@agency.com")
        activities = get_project_activity("prj_001").json()["activities"]
        assert len(activities) > 0
        act = activities[0]
        for field in (
            "id",
            "projectId",
            "userId",
            "userName",
            "type",
            "description",
            "timestamp",
        ):
            assert field in act, f"Missing activity field: {field}"
        client.cookies.clear()

    def test_all_activities_belong_to_requested_project(self):
        login("owner@agency.com")
        activities = get_project_activity("prj_001").json()["activities"]
        for act in activities:
            assert act["projectId"] == "prj_001"
        client.cookies.clear()

    def test_activities_are_ordered_by_timestamp_desc(self):
        """Activities must be returned in descending timestamp order."""
        login("owner@agency.com")
        activities = get_project_activity("prj_001").json()["activities"]
        timestamps = [act["timestamp"] for act in activities]
        assert timestamps == sorted(timestamps, reverse=True)
        client.cookies.clear()

    def test_metadata_is_dict_or_null(self):
        login("owner@agency.com")
        activities = get_project_activity("prj_001").json()["activities"]
        for act in activities:
            assert act["metadata"] is None or isinstance(act["metadata"], dict)
        client.cookies.clear()

    def test_user_name_is_resolved(self):
        """userName should be a non-empty string (not a raw user ID)."""
        login("owner@agency.com")
        activities = get_project_activity("prj_001").json()["activities"]
        for act in activities:
            assert isinstance(act["userName"], str)
            assert len(act["userName"]) > 0
            assert not act["userName"].startswith("usr_")
        client.cookies.clear()

    def test_no_server_error_on_valid_request(self):
        login("owner@agency.com")
        assert get_project_activity("prj_001").status_code < 500
        client.cookies.clear()


# =====================================================
# SEED DATA VERIFICATION
# =====================================================


class TestSeedData:
    def test_prj_001_has_12_activities(self):
        """prj_001 has act_001 through act_012."""
        login("owner@agency.com")
        activities = get_project_activity("prj_001").json()["activities"]
        assert len(activities) == 12
        client.cookies.clear()

    def test_prj_002_has_8_activities(self):
        """prj_002 has act_013 through act_020."""
        login("owner@agency.com")
        activities = get_project_activity("prj_002").json()["activities"]
        assert len(activities) == 8
        client.cookies.clear()

    def test_prj_003_has_7_activities(self):
        """prj_003 has act_021 through act_027."""
        login("owner@agency.com")
        activities = get_project_activity("prj_003").json()["activities"]
        assert len(activities) == 7
        client.cookies.clear()

    def test_prj_004_has_3_activities(self):
        """prj_004 has act_028 through act_030."""
        login("owner@agency.com")
        activities = get_project_activity("prj_004").json()["activities"]
        assert len(activities) == 3
        client.cookies.clear()

    def test_first_activity_is_most_recent(self):
        """prj_001 first entry is act_012 (2026-03-14), userName is Vikram Patel."""
        login("owner@agency.com")
        activities = get_project_activity("prj_001").json()["activities"]
        first = activities[0]
        assert first["id"] == "act_012"
        assert first["type"] == "task_status_changed"
        assert first["userName"] == "Vikram Patel"
        assert "2026-03-14" in first["timestamp"]
        client.cookies.clear()

    def test_activity_with_metadata_has_dict(self):
        """act_004 has metadata with taskId and taskTitle."""
        login("owner@agency.com")
        activities = get_project_activity("prj_001").json()["activities"]
        act_004 = next(a for a in activities if a["id"] == "act_004")
        assert act_004["metadata"] is not None
        assert isinstance(act_004["metadata"], dict)
        assert "taskId" in act_004["metadata"]
        assert "taskTitle" in act_004["metadata"]
        client.cookies.clear()

    def test_activity_without_metadata_has_null(self):
        """act_001 has no metadata (None)."""
        login("owner@agency.com")
        activities = get_project_activity("prj_001").json()["activities"]
        act_001 = next(a for a in activities if a["id"] == "act_001")
        assert act_001["metadata"] is None
        client.cookies.clear()

"""
Tests for GET /api/tasks/{task_id}/activity

Tests cover:
- Authentication (401)
- Role-based access control (200 / 403)
- 404 for missing tasks
- Response structure
- Activities ordered by timestamp descending
- Seed data verification (activities with taskId in metadata)
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def login(email: str, password: str = "123456"):
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, f"Login failed for {email}"


def get_task_activity(task_id: str):
    return client.get(f"/api/tasks/{task_id}/activity")


class TestAuthentication:
    def test_unauthenticated_returns_401(self):
        client.cookies.clear()
        response = get_task_activity("tsk_001")
        assert response.status_code == 401

    def test_authenticated_owner_returns_200(self):
        login("owner@agency.com")
        response = get_task_activity("tsk_001")
        assert response.status_code == 200
        client.cookies.clear()


class TestNotFound:
    def test_nonexistent_task_returns_404(self):
        login("owner@agency.com")
        response = get_task_activity("tsk_nonexistent")
        assert response.status_code == 404
        assert response.json()["detail"] == "Task not found"
        client.cookies.clear()


class TestRoleBasedAccessControl:
    def test_agency_owner_can_access_any_task(self):
        login("owner@agency.com")
        for task_id in ["tsk_001", "tsk_011", "tsk_021", "tsk_028"]:
            response = get_task_activity(task_id)
            assert response.status_code == 200, f"Failed for {task_id}"
        client.cookies.clear()

    def test_ops_admin_can_access_any_task(self):
        login("ops@agency.com")
        for task_id in ["tsk_001", "tsk_015", "tsk_025"]:
            response = get_task_activity(task_id)
            assert response.status_code == 200, f"Failed for {task_id}"
        client.cookies.clear()

    def test_project_manager_can_access_task_in_managed_project(self):
        login("pm@agency.com")
        response = get_task_activity("tsk_001")
        assert response.status_code == 200
        response = get_task_activity("tsk_021")
        assert response.status_code == 200
        client.cookies.clear()

    def test_project_manager_cannot_access_task_in_other_project(self):
        login("pm@agency.com")
        response = get_task_activity("tsk_011")
        assert response.status_code == 403
        assert "access" in response.json()["detail"].lower()
        client.cookies.clear()

    def test_project_manager2_can_access_own_project_task(self):
        login("pm2@agency.com")
        response = get_task_activity("tsk_011")
        assert response.status_code == 200
        client.cookies.clear()

    def test_project_manager2_cannot_access_other_project_task(self):
        login("pm2@agency.com")
        response = get_task_activity("tsk_001")
        assert response.status_code == 403
        client.cookies.clear()

    def test_team_member_can_access_own_assigned_task(self):
        login("copy@agency.com")
        response = get_task_activity("tsk_001")
        assert response.status_code == 200
        client.cookies.clear()

    def test_team_member_cannot_access_other_members_task(self):
        login("copy@agency.com")
        response = get_task_activity("tsk_002")
        assert response.status_code == 403
        client.cookies.clear()

    def test_team_member_dev_can_access_own_task(self):
        login("dev@agency.com")
        response = get_task_activity("tsk_002")
        assert response.status_code == 200
        client.cookies.clear()

    def test_client_can_access_task_in_own_project(self):
        login("client@agency.com")
        response = get_task_activity("tsk_001")
        assert response.status_code == 200
        client.cookies.clear()

    def test_client_cannot_access_task_in_other_project(self):
        login("client@agency.com")
        response = get_task_activity("tsk_011")
        assert response.status_code == 403
        client.cookies.clear()

    def test_client2_can_access_own_project_task(self):
        login("client2@agency.com")
        response = get_task_activity("tsk_011")
        assert response.status_code == 200
        client.cookies.clear()


class TestResponseStructure:
    def test_response_has_activities_key(self):
        login("owner@agency.com")
        data = get_task_activity("tsk_001").json()
        assert "activities" in data
        assert isinstance(data["activities"], list)
        client.cookies.clear()

    def test_activity_item_has_required_fields(self):
        login("owner@agency.com")
        activities = get_task_activity("tsk_001").json()["activities"]
        if len(activities) > 0:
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

    def test_activities_are_ordered_by_timestamp_desc(self):
        login("owner@agency.com")
        activities = get_task_activity("tsk_001").json()["activities"]
        if len(activities) > 1:
            timestamps = [act["timestamp"] for act in activities]
            assert timestamps == sorted(timestamps, reverse=True)
        client.cookies.clear()

    def test_metadata_is_dict_or_null(self):
        login("owner@agency.com")
        activities = get_task_activity("tsk_001").json()["activities"]
        for act in activities:
            assert act["metadata"] is None or isinstance(act["metadata"], dict)
        client.cookies.clear()

    def test_user_name_is_resolved(self):
        login("owner@agency.com")
        activities = get_task_activity("tsk_001").json()["activities"]
        for act in activities:
            assert isinstance(act["userName"], str)
            assert len(act["userName"]) > 0
            assert not act["userName"].startswith("usr_")
        client.cookies.clear()

    def test_no_server_error_on_valid_request(self):
        login("owner@agency.com")
        assert get_task_activity("tsk_001").status_code < 500
        client.cookies.clear()


class TestSeedData:
    def test_tsk_001_has_activity(self):
        login("owner@agency.com")
        activities = get_task_activity("tsk_001").json()["activities"]
        act_ids = [a["id"] for a in activities]
        assert "act_004" in act_ids
        client.cookies.clear()

    def test_tsk_001_activity_details(self):
        login("owner@agency.com")
        activities = get_task_activity("tsk_001").json()["activities"]
        act_004 = next((a for a in activities if a["id"] == "act_004"), None)
        assert act_004 is not None
        assert act_004["type"] == "task_status_changed"
        assert act_004["userName"] == "Neha Sharma"
        assert "User Research Interviews" in act_004["description"]
        client.cookies.clear()

    def test_tsk_002_has_activity(self):
        login("owner@agency.com")
        activities = get_task_activity("tsk_002").json()["activities"]
        act_ids = [a["id"] for a in activities]
        assert "act_005" in act_ids
        client.cookies.clear()

    def test_tsk_003_has_activity(self):
        login("owner@agency.com")
        activities = get_task_activity("tsk_003").json()["activities"]
        act_ids = [a["id"] for a in activities]
        assert "act_007" in act_ids
        client.cookies.clear()

    def test_activity_with_metadata(self):
        login("owner@agency.com")
        activities = get_task_activity("tsk_001").json()["activities"]
        act_004 = next((a for a in activities if a["id"] == "act_004"), None)
        assert act_004 is not None
        assert act_004["metadata"] is not None
        assert "taskId" in act_004["metadata"]
        client.cookies.clear()

    def test_task_without_activity_returns_empty_list(self):
        login("owner@agency.com")
        activities = get_task_activity("tsk_028").json()["activities"]
        assert activities == []
        client.cookies.clear()

    def test_project_id_matches_task_project(self):
        login("owner@agency.com")
        activities = get_task_activity("tsk_001").json()["activities"]
        for act in activities:
            assert act["projectId"] == "prj_001"
        client.cookies.clear()

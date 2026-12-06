"""
Tests for GET /api/projects/{projectId}/milestones.

Tests cover:
- Authentication (401)
- 404 for missing project
- Role-based access control (all 5 roles)
- Response structure: milestones array + stats object
- Stats counts match seed data
- Milestone items have required fields including task counts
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


def get_project_milestones(project_id: str):
    return client.get(f"/api/projects/{project_id}/milestones")


# =====================================================
# AUTHENTICATION
# =====================================================


class TestAuthentication:
    def test_unauthenticated_returns_401(self):
        client.cookies.clear()
        response = get_project_milestones("prj_001")
        assert response.status_code == 401

    def test_authenticated_owner_returns_200(self):
        login("owner@agency.com")
        response = get_project_milestones("prj_001")
        assert response.status_code == 200
        client.cookies.clear()


# =====================================================
# 404
# =====================================================


class TestNotFound:
    def test_nonexistent_project_returns_404(self):
        login("owner@agency.com")
        response = get_project_milestones("prj_nonexistent")
        assert response.status_code == 404
        assert response.json()["detail"] == "Project not found"
        client.cookies.clear()


# =====================================================
# ROLE-BASED ACCESS CONTROL
# =====================================================


class TestRoleBasedAccessControl:
    def test_agency_owner_can_access_any_project(self):
        login("owner@agency.com")
        assert get_project_milestones("prj_001").status_code == 200
        assert get_project_milestones("prj_002").status_code == 200
        assert get_project_milestones("prj_003").status_code == 200
        assert get_project_milestones("prj_004").status_code == 200
        client.cookies.clear()

    def test_ops_admin_can_access_any_project(self):
        login("ops@agency.com")
        assert get_project_milestones("prj_001").status_code == 200
        assert get_project_milestones("prj_004").status_code == 200
        client.cookies.clear()

    def test_project_manager_can_access_managed_project(self):
        """pm@agency.com (usr_003) manages prj_001 and prj_003."""
        login("pm@agency.com")
        assert get_project_milestones("prj_001").status_code == 200
        assert get_project_milestones("prj_003").status_code == 200
        client.cookies.clear()

    def test_project_manager_cannot_access_unmanaged_project(self):
        """pm@agency.com does NOT manage prj_002 or prj_004."""
        login("pm@agency.com")
        response = get_project_milestones("prj_002")
        assert response.status_code == 403
        assert "access" in response.json()["detail"].lower()
        client.cookies.clear()

    def test_project_manager2_can_access_own_projects(self):
        """pm2@agency.com (usr_004) manages prj_002 and prj_004."""
        login("pm2@agency.com")
        assert get_project_milestones("prj_002").status_code == 200
        assert get_project_milestones("prj_004").status_code == 200
        client.cookies.clear()

    def test_project_manager2_cannot_access_other_projects(self):
        login("pm2@agency.com")
        response = get_project_milestones("prj_001")
        assert response.status_code == 403
        client.cookies.clear()

    def test_team_member_can_access_own_project(self):
        """copy@agency.com (usr_007) is a member of prj_001."""
        login("copy@agency.com")
        assert get_project_milestones("prj_001").status_code == 200
        client.cookies.clear()

    def test_team_member_cannot_access_other_project(self):
        """copy@agency.com (usr_007) is NOT a member of prj_003."""
        login("copy@agency.com")
        response = get_project_milestones("prj_003")
        assert response.status_code == 403
        client.cookies.clear()

    def test_client_can_access_own_project(self):
        """client@agency.com (usr_009) -> cli_001 -> prj_001."""
        login("client@agency.com")
        response = get_project_milestones("prj_001")
        assert response.status_code == 200
        client.cookies.clear()

    def test_client_cannot_access_other_project(self):
        """client@agency.com is NOT linked to prj_002."""
        login("client@agency.com")
        response = get_project_milestones("prj_002")
        assert response.status_code == 403
        client.cookies.clear()


# =====================================================
# RESPONSE STRUCTURE
# =====================================================


class TestResponseStructure:
    def test_response_has_milestones_and_stats(self):
        login("owner@agency.com")
        data = get_project_milestones("prj_001").json()
        assert "milestones" in data
        assert "stats" in data
        assert isinstance(data["milestones"], list)
        client.cookies.clear()

    def test_stats_has_all_required_fields(self):
        """stats must include total, pending, inProgress, completed, overdue."""
        login("owner@agency.com")
        stats = get_project_milestones("prj_001").json()["stats"]
        for field in ("total", "pending", "inProgress", "completed", "overdue"):
            assert field in stats, f"Missing stats field: {field}"
        client.cookies.clear()

    def test_stats_counts_are_non_negative_integers(self):
        login("owner@agency.com")
        stats = get_project_milestones("prj_001").json()["stats"]
        for field in ("total", "pending", "inProgress", "completed", "overdue"):
            assert isinstance(stats[field], int)
            assert stats[field] >= 0
        client.cookies.clear()

    def test_stats_total_equals_sum_of_statuses(self):
        """total must equal pending + inProgress + completed + overdue."""
        login("owner@agency.com")
        stats = get_project_milestones("prj_001").json()["stats"]
        computed = (
            stats["pending"]
            + stats["inProgress"]
            + stats["completed"]
            + stats["overdue"]
        )
        assert stats["total"] == computed
        client.cookies.clear()

    def test_milestone_item_has_required_fields(self):
        """Each milestone must include all expected fields."""
        login("owner@agency.com")
        milestones = get_project_milestones("prj_001").json()["milestones"]
        assert len(milestones) > 0
        ms = milestones[0]
        for field in (
            "id",
            "projectId",
            "title",
            "description",
            "dueDate",
            "status",
            "order",
            "totalTasks",
            "completedTasks",
        ):
            assert field in ms, f"Missing milestone field: {field}"
        client.cookies.clear()

    def test_all_milestones_belong_to_requested_project(self):
        login("owner@agency.com")
        milestones = get_project_milestones("prj_001").json()["milestones"]
        for ms in milestones:
            assert ms["projectId"] == "prj_001"
        client.cookies.clear()

    def test_milestones_are_ordered(self):
        """Milestones must be returned in ascending order."""
        login("owner@agency.com")
        milestones = get_project_milestones("prj_001").json()["milestones"]
        orders = [ms["order"] for ms in milestones]
        assert orders == sorted(orders)
        client.cookies.clear()

    def test_task_counts_are_non_negative(self):
        login("owner@agency.com")
        milestones = get_project_milestones("prj_001").json()["milestones"]
        for ms in milestones:
            assert isinstance(ms["totalTasks"], int)
            assert ms["totalTasks"] >= 0
            assert isinstance(ms["completedTasks"], int)
            assert ms["completedTasks"] >= 0
        client.cookies.clear()

    def test_completed_tasks_not_greater_than_total(self):
        login("owner@agency.com")
        milestones = get_project_milestones("prj_001").json()["milestones"]
        for ms in milestones:
            assert ms["completedTasks"] <= ms["totalTasks"]
        client.cookies.clear()

    def test_no_server_error_on_valid_request(self):
        login("owner@agency.com")
        assert get_project_milestones("prj_001").status_code < 500
        client.cookies.clear()


# =====================================================
# SEED DATA VERIFICATION
# =====================================================


class TestSeedData:
    def test_prj_001_has_4_milestones(self):
        """prj_001 has ms_001 through ms_004."""
        login("owner@agency.com")
        milestones = get_project_milestones("prj_001").json()["milestones"]
        assert len(milestones) == 4
        client.cookies.clear()

    def test_prj_001_stats(self):
        """prj_001: 2 completed, 0 in_progress, 2 pending, 0 overdue."""
        login("owner@agency.com")
        stats = get_project_milestones("prj_001").json()["stats"]
        assert stats["total"] == 4
        assert stats["completed"] == 2
        assert stats["inProgress"] == 0
        assert stats["pending"] == 2
        assert stats["overdue"] == 0
        client.cookies.clear()

    def test_prj_001_first_milestone(self):
        """ms_001 is Discovery & Research, completed, order 1."""
        login("owner@agency.com")
        milestones = get_project_milestones("prj_001").json()["milestones"]
        ms = milestones[0]
        assert ms["id"] == "ms_001"
        assert ms["title"] == "Discovery & Research"
        assert ms["status"] == "completed"
        assert ms["order"] == 1
        client.cookies.clear()

    def test_prj_001_milestone_task_counts(self):
        """ms_001 has 2 tasks (tsk_001, tsk_002), both done."""
        login("owner@agency.com")
        milestones = get_project_milestones("prj_001").json()["milestones"]
        ms_001 = next(m for m in milestones if m["id"] == "ms_001")
        assert ms_001["totalTasks"] == 2
        assert ms_001["completedTasks"] == 2
        client.cookies.clear()

    def test_prj_002_has_4_milestones(self):
        login("owner@agency.com")
        milestones = get_project_milestones("prj_002").json()["milestones"]
        assert len(milestones) == 4
        client.cookies.clear()

    def test_prj_002_stats(self):
        """prj_002: 2 completed, 1 in_progress, 1 pending."""
        login("owner@agency.com")
        stats = get_project_milestones("prj_002").json()["stats"]
        assert stats["total"] == 4
        assert stats["completed"] == 2
        assert stats["inProgress"] == 1
        assert stats["pending"] == 1
        client.cookies.clear()

    def test_prj_003_has_4_milestones(self):
        login("owner@agency.com")
        milestones = get_project_milestones("prj_003").json()["milestones"]
        assert len(milestones) == 4
        client.cookies.clear()

    def test_prj_003_stats(self):
        """prj_003: 3 completed, 0 in_progress, 1 pending."""
        login("owner@agency.com")
        stats = get_project_milestones("prj_003").json()["stats"]
        assert stats["total"] == 4
        assert stats["completed"] == 3
        assert stats["inProgress"] == 0
        assert stats["pending"] == 1
        client.cookies.clear()

    def test_prj_004_has_5_milestones(self):
        login("owner@agency.com")
        milestones = get_project_milestones("prj_004").json()["milestones"]
        assert len(milestones) == 5
        client.cookies.clear()

    def test_prj_004_stats(self):
        """prj_004: 0 completed, 0 in_progress, 5 pending."""
        login("owner@agency.com")
        stats = get_project_milestones("prj_004").json()["stats"]
        assert stats["total"] == 5
        assert stats["completed"] == 0
        assert stats["inProgress"] == 0
        assert stats["pending"] == 5
        client.cookies.clear()

    def test_prj_004_all_milestones_pending(self):
        login("owner@agency.com")
        milestones = get_project_milestones("prj_004").json()["milestones"]
        for ms in milestones:
            assert ms["status"] == "pending"
        client.cookies.clear()

    def test_ms_002_has_4_tasks_with_1_completed(self):
        """ms_002 has tsk_003(done), tsk_004(in_progress), tsk_005(in_progress), tsk_009(in_review)."""
        login("owner@agency.com")
        milestones = get_project_milestones("prj_001").json()["milestones"]
        ms_002 = next(m for m in milestones if m["id"] == "ms_002")
        assert ms_002["totalTasks"] == 4
        assert ms_002["completedTasks"] == 1
        client.cookies.clear()

    def test_ms_007_has_task_counts(self):
        """ms_007 (prj_002) has tsk_015(in_progress), tsk_016(in_progress), tsk_017(in_review), tsk_019(todo)."""
        login("owner@agency.com")
        milestones = get_project_milestones("prj_002").json()["milestones"]
        ms_007 = next(m for m in milestones if m["id"] == "ms_007")
        assert ms_007["totalTasks"] == 4
        assert ms_007["completedTasks"] == 0
        client.cookies.clear()

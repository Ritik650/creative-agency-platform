"""
Tests for GET /api/milestones.

Tests cover:
- Authentication (401)
- Role-based access control (all 5 roles)
- Response structure
- Filtering by status and project
- Pagination
- Stats calculation
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def login(email: str, password: str = "123456"):
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, f"Login failed for {email}"


def get_milestones(params: dict | None = None):
    return client.get("/api/milestones/", params=params)


class TestAuthentication:
    def test_unauthenticated_returns_401(self):
        client.cookies.clear()
        response = get_milestones()
        assert response.status_code == 401

    def test_authenticated_returns_200(self, db_session):
        login("owner@agency.com")
        response = get_milestones()
        assert response.status_code == 200
        client.cookies.clear()


class TestRoleBasedAccessControl:
    def test_agency_owner_sees_all_milestones(self, db_session):
        login("owner@agency.com")
        response = get_milestones()
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 17
        client.cookies.clear()

    def test_ops_admin_sees_all_milestones(self, db_session):
        login("ops@agency.com")
        response = get_milestones()
        assert response.status_code == 200
        assert response.json()["total"] == 17
        client.cookies.clear()

    def test_project_manager_sees_only_managed_projects(self, db_session):
        login("pm@agency.com")
        response = get_milestones()
        assert response.status_code == 200
        data = response.json()
        for ms in data["milestones"]:
            assert ms["projectId"] in ["prj_001", "prj_003"]
        client.cookies.clear()

    def test_team_member_sees_only_assigned_projects(self, db_session):
        login("copy@agency.com")
        response = get_milestones()
        assert response.status_code == 200
        data = response.json()
        for ms in data["milestones"]:
            assert ms["projectId"] in ["prj_001", "prj_002", "prj_004"]
        client.cookies.clear()

    def test_client_sees_only_own_projects(self, db_session):
        login("client@agency.com")
        response = get_milestones()
        assert response.status_code == 200
        data = response.json()
        for ms in data["milestones"]:
            assert ms["projectId"] == "prj_001"
        client.cookies.clear()


class TestResponseStructure:
    def test_response_has_required_fields(self, db_session):
        login("owner@agency.com")
        data = get_milestones().json()
        assert "milestones" in data
        assert "total" in data
        assert "page" in data
        assert "limit" in data
        assert "totalPages" in data
        assert "stats" in data
        client.cookies.clear()

    def test_milestone_item_has_required_fields(self, db_session):
        login("owner@agency.com")
        milestones = get_milestones().json()["milestones"]
        if len(milestones) > 0:
            ms = milestones[0]
            for field in [
                "id",
                "projectId",
                "projectName",
                "title",
                "description",
                "dueDate",
                "status",
                "order",
                "totalTasks",
                "completedTasks",
            ]:
                assert field in ms, f"Missing field: {field}"
        client.cookies.clear()

    def test_stats_has_required_fields(self, db_session):
        login("owner@agency.com")
        stats = get_milestones().json()["stats"]
        for field in ["total", "pending", "inProgress", "completed", "overdue"]:
            assert field in stats
        client.cookies.clear()


class TestFiltering:
    def test_filter_by_status(self, db_session):
        login("owner@agency.com")
        response = get_milestones({"status": "completed"})
        assert response.status_code == 200
        data = response.json()
        for ms in data["milestones"]:
            assert ms["status"] == "completed"
        client.cookies.clear()

    def test_filter_by_project(self, db_session):
        login("owner@agency.com")
        response = get_milestones({"project_id": "prj_001"})
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 4
        for ms in data["milestones"]:
            assert ms["projectId"] == "prj_001"
        client.cookies.clear()


class TestPagination:
    def test_default_pagination(self, db_session):
        login("owner@agency.com")
        data = get_milestones().json()
        assert data["page"] == 1
        assert data["limit"] == 20
        client.cookies.clear()

    def test_custom_pagination(self, db_session):
        login("owner@agency.com")
        data = get_milestones({"page": 1, "limit": 5}).json()
        assert len(data["milestones"]) <= 5
        client.cookies.clear()


class TestStats:
    def test_stats_match_milestone_counts(self, db_session):
        login("owner@agency.com")
        data = get_milestones().json()
        stats = data["stats"]
        computed = (
            stats["pending"]
            + stats["inProgress"]
            + stats["completed"]
            + stats["overdue"]
        )
        assert stats["total"] == computed
        client.cookies.clear()

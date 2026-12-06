"""
Tests for PATCH /api/milestones/{milestone_id}.

Tests cover:
- Authentication (401)
- 404 for missing milestone
- Role-based access control
- Validation errors
- Partial update behaviour
- Response structure (200)
"""

import pytest
from fastapi.testclient import TestClient


def login(client: TestClient, email: str, password: str = "123456"):
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, f"Login failed for {email}"


def update_milestone(client: TestClient, milestone_id: str, payload: dict):
    return client.patch(f"/api/milestones/{milestone_id}", json=payload)


class TestAuthentication:
    def test_unauthenticated_returns_401(self, client: TestClient):
        client.cookies.clear()
        response = update_milestone(client, "ms_001", {"status": "in_progress"})
        assert response.status_code == 401

    def test_authenticated_owner_can_update(self, client: TestClient):
        login(client, "owner@agency.com")
        response = update_milestone(client, "ms_001", {"title": "Updated Title"})
        assert response.status_code == 200
        client.cookies.clear()


class TestNotFound:
    def test_nonexistent_milestone_returns_404(self, client: TestClient):
        login(client, "owner@agency.com")
        response = update_milestone(client, "ms_nonexistent", {"status": "completed"})
        assert response.status_code == 404
        assert response.json()["detail"] == "Milestone not found"
        client.cookies.clear()


class TestRoleBasedAccessControl:
    def test_agency_owner_can_update_any_milestone(self, client: TestClient):
        login(client, "owner@agency.com")
        response = update_milestone(client, "ms_001", {"title": "Owner Update"})
        assert response.status_code == 200
        client.cookies.clear()

    def test_ops_admin_can_update_any_milestone(self, client: TestClient):
        login(client, "ops@agency.com")
        response = update_milestone(client, "ms_001", {"title": "Ops Update"})
        assert response.status_code == 200
        client.cookies.clear()

    def test_project_manager_can_update_in_managed_project(self, client: TestClient):
        login(client, "pm@agency.com")
        response = update_milestone(client, "ms_001", {"title": "PM Update"})
        assert response.status_code == 200
        client.cookies.clear()

    def test_project_manager_cannot_update_unmanaged_milestone(
        self, client: TestClient
    ):
        login(client, "pm@agency.com")
        response = update_milestone(client, "ms_005", {"title": "PM Update"})
        assert response.status_code == 403
        client.cookies.clear()

    def test_team_member_cannot_update_milestone(self, client: TestClient):
        login(client, "copy@agency.com")
        response = update_milestone(client, "ms_001", {"title": "TM Update"})
        assert response.status_code == 403
        client.cookies.clear()

    def test_client_cannot_update_milestone(self, client: TestClient):
        login(client, "client@agency.com")
        response = update_milestone(client, "ms_001", {"title": "Client Update"})
        assert response.status_code == 403
        client.cookies.clear()


class TestValidation:
    def test_invalid_status_returns_422(self, client: TestClient):
        login(client, "owner@agency.com")
        response = update_milestone(client, "ms_001", {"status": "invalid_status"})
        assert response.status_code == 422
        client.cookies.clear()

    def test_invalid_order_zero_returns_422(self, client: TestClient):
        login(client, "owner@agency.com")
        response = update_milestone(client, "ms_001", {"order": 0})
        assert response.status_code == 422
        client.cookies.clear()

    def test_invalid_order_negative_returns_422(self, client: TestClient):
        login(client, "owner@agency.com")
        response = update_milestone(client, "ms_001", {"order": -1})
        assert response.status_code == 422
        client.cookies.clear()

    def test_nonexistent_project_returns_404(self, client: TestClient):
        login(client, "owner@agency.com")
        response = update_milestone(client, "ms_001", {"projectId": "prj_nonexistent"})
        assert response.status_code == 404
        client.cookies.clear()


class TestPartialUpdate:
    def test_only_title_is_updated(self, client: TestClient):
        login(client, "owner@agency.com")
        original = client.get("/api/milestones/ms_003").json()

        response = update_milestone(client, "ms_003", {"title": "Partial Update Test"})
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == "Partial Update Test"
        assert data["status"] == original["status"]
        assert data["order"] == original["order"]
        client.cookies.clear()

    def test_empty_body_returns_current_values(self, client: TestClient):
        login(client, "owner@agency.com")
        response = update_milestone(client, "ms_001", {})
        assert response.status_code == 200
        data = response.json()
        assert "id" in data
        assert "title" in data
        client.cookies.clear()

    def test_update_multiple_fields(self, client: TestClient):
        login(client, "owner@agency.com")
        response = update_milestone(
            client,
            "ms_003",
            {
                "title": "Multi Update",
                "status": "in_progress",
                "order": 99,
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == "Multi Update"
        assert data["status"] == "in_progress"
        assert data["order"] == 99
        client.cookies.clear()

    def test_changes_persist_after_refetch(self, client: TestClient):
        login(client, "owner@agency.com")
        update_milestone(client, "ms_003", {"title": "Persistence Check"})

        get_response = client.get("/api/milestones/ms_003")
        assert get_response.json()["title"] == "Persistence Check"
        client.cookies.clear()


class TestResponseStructure:
    def test_response_has_required_fields(self, client: TestClient):
        login(client, "owner@agency.com")
        response = update_milestone(client, "ms_001", {"status": "pending"})
        assert response.status_code == 200
        data = response.json()
        for field in [
            "id",
            "projectId",
            "title",
            "description",
            "dueDate",
            "status",
            "order",
            "updatedAt",
        ]:
            assert field in data, f"Missing field: {field}"
        client.cookies.clear()

    def test_updated_at_is_today(self, client: TestClient):
        from datetime import date

        login(client, "owner@agency.com")
        response = update_milestone(client, "ms_001", {"title": "Date Check"})
        assert response.json()["updatedAt"] == date.today().isoformat()
        client.cookies.clear()

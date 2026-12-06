"""
Tests for GET /api/timesheets/pending-approval.

Tests cover:
- Authentication (401)
- Role-based access control
- Response structure
"""

import pytest
from fastapi.testclient import TestClient


def login(client: TestClient, email: str, password: str = "123456"):
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, f"Login failed for {email}"


def get_pending_approvals(client: TestClient):
    return client.get("/api/timesheets/pending-approval")


class TestAuthentication:
    def test_unauthenticated_returns_401(self, client: TestClient):
        client.cookies.clear()
        response = get_pending_approvals(client)
        assert response.status_code == 401

    def test_authenticated_returns_200(self, client: TestClient):
        login(client, "owner@agency.com")
        response = get_pending_approvals(client)
        assert response.status_code == 200
        client.cookies.clear()


class TestResponseStructure:
    def test_response_has_entries_and_total(self, client: TestClient):
        login(client, "owner@agency.com")
        data = get_pending_approvals(client).json()
        assert "entries" in data
        assert "total" in data
        assert isinstance(data["entries"], list)
        client.cookies.clear()

    def test_entry_has_required_fields(self, client: TestClient):
        login(client, "owner@agency.com")
        data = get_pending_approvals(client).json()
        if len(data["entries"]) > 0:
            entry = data["entries"][0]
            for field in (
                "id",
                "userId",
                "userName",
                "taskId",
                "taskTitle",
                "projectId",
                "projectName",
                "date",
                "hours",
                "description",
                "billable",
                "status",
            ):
                assert field in entry, f"Missing entry field: {field}"
        client.cookies.clear()


class TestRoleBasedAccess:
    def test_agency_owner_can_see_pending(self, client: TestClient):
        login(client, "owner@agency.com")
        response = get_pending_approvals(client)
        assert response.status_code == 200
        client.cookies.clear()

    def test_ops_admin_can_see_pending(self, client: TestClient):
        login(client, "ops@agency.com")
        response = get_pending_approvals(client)
        assert response.status_code == 200
        client.cookies.clear()

    def test_project_manager_can_see_pending(self, client: TestClient):
        login(client, "pm@agency.com")
        response = get_pending_approvals(client)
        assert response.status_code == 200
        client.cookies.clear()

    def test_team_member_cannot_see_pending(self, client: TestClient):
        login(client, "dev@agency.com")
        response = get_pending_approvals(client)
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 0
        assert len(data["entries"]) == 0
        client.cookies.clear()


class TestOnlySubmittedEntries:
    def test_all_entries_are_submitted(self, client: TestClient):
        login(client, "owner@agency.com")
        data = get_pending_approvals(client).json()
        for entry in data["entries"]:
            assert entry["status"] == "submitted"
        client.cookies.clear()

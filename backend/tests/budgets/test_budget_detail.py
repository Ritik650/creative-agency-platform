"""
Tests for GET /api/budgets/{budget_id}.

Tests cover:
- Authentication (401)
- 404 for non-existent budget
- Role-based access control
- Response includes line items
"""

import pytest
from fastapi.testclient import TestClient


def login(client: TestClient, email: str, password: str = "123456"):
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, f"Login failed for {email}"


def get_budget_detail(client: TestClient, budget_id: str):
    return client.get(f"/api/budgets/{budget_id}")


class TestAuthentication:
    def test_unauthenticated_returns_401(self, client: TestClient):
        client.cookies.clear()
        response = get_budget_detail(client, "bud_001")
        assert response.status_code == 401

    def test_authenticated_returns_200(self, client: TestClient):
        login(client, "owner@agency.com")
        response = get_budget_detail(client, "bud_001")
        assert response.status_code == 200


class TestNotFound:
    def test_nonexistent_budget_returns_404(self, client: TestClient):
        login(client, "owner@agency.com")
        response = get_budget_detail(client, "bud_nonexistent")
        assert response.status_code == 404
        assert response.json()["detail"] == "Budget not found"


class TestRoleBasedAccessControl:
    def test_agency_owner_can_access_any_budget(self, client: TestClient):
        login(client, "owner@agency.com")
        assert get_budget_detail(client, "bud_001").status_code == 200
        assert get_budget_detail(client, "bud_003").status_code == 200

    def test_ops_admin_can_access_any_budget(self, client: TestClient):
        login(client, "ops@agency.com")
        assert get_budget_detail(client, "bud_001").status_code == 200

    def test_project_manager_can_access_managed_project_budget(
        self, client: TestClient
    ):
        login(client, "pm@agency.com")
        assert get_budget_detail(client, "bud_001").status_code == 200

    def test_project_manager_cannot_access_unmanaged_project_budget(
        self, client: TestClient
    ):
        login(client, "pm@agency.com")
        response = get_budget_detail(client, "bud_003")
        assert response.status_code == 403

    def test_team_member_can_access_own_project_budget(self, client: TestClient):
        login(client, "dev@agency.com")
        response = get_budget_detail(client, "bud_001")
        assert response.status_code == 200

    def test_team_member_cannot_access_other_project_budget(self, client: TestClient):
        login(client, "dev@agency.com")
        response = get_budget_detail(client, "bud_003")
        assert response.status_code == 403

    def test_client_can_access_own_budget(self, client: TestClient):
        login(client, "client@agency.com")
        response = get_budget_detail(client, "bud_001")
        assert response.status_code == 200

    def test_client_cannot_access_other_budget(self, client: TestClient):
        login(client, "client@agency.com")
        response = get_budget_detail(client, "bud_003")
        assert response.status_code == 403


class TestResponseStructure:
    def test_response_has_required_fields(self, client: TestClient):
        login(client, "owner@agency.com")
        data = get_budget_detail(client, "bud_001").json()
        for field in (
            "id",
            "projectId",
            "projectName",
            "title",
            "description",
            "requestedBy",
            "requestedByName",
            "status",
            "lineItems",
            "totalAmount",
            "submittedAt",
            "agencyApprovedBy",
            "agencyApprovedByName",
            "agencyApprovedAt",
            "clientApprovedBy",
            "clientApprovedByName",
            "clientApprovedAt",
            "notes",
        ):
            assert field in data, f"Missing field: {field}"

    def test_line_items_have_required_fields(self, client: TestClient):
        login(client, "owner@agency.com")
        data = get_budget_detail(client, "bud_001").json()
        assert isinstance(data["lineItems"], list)
        assert len(data["lineItems"]) > 0
        for li in data["lineItems"]:
            for field in (
                "id",
                "description",
                "category",
                "quantity",
                "unitCost",
                "total",
            ):
                assert field in li, f"Missing line item field: {field}"

    def test_line_items_total_matches_budget_total(self, client: TestClient):
        login(client, "owner@agency.com")
        data = get_budget_detail(client, "bud_001").json()
        line_items_total = sum(li["total"] for li in data["lineItems"])
        assert abs(line_items_total - data["totalAmount"]) < 0.01


class TestSeedData:
    def test_bud_001_has_expected_data(self, client: TestClient, reset_budgets):
        login(client, "owner@agency.com")
        data = get_budget_detail(client, "bud_001").json()
        assert data["id"] == "bud_001"
        assert data["projectId"] == "prj_001"
        assert data["status"] == "approved"
        assert data["agencyApprovedBy"] is not None
        assert data["clientApprovedBy"] is not None
        assert len(data["lineItems"]) == 4

    def test_bud_004_has_expected_data(self, client: TestClient, reset_budgets):
        login(client, "owner@agency.com")
        data = get_budget_detail(client, "bud_004").json()
        assert data["id"] == "bud_004"
        assert data["projectId"] == "prj_002"
        assert data["status"] == "pending"
        assert data["agencyApprovedBy"] is None
        assert data["clientApprovedBy"] is None

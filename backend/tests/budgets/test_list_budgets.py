"""
Tests for GET /api/budgets.

Tests cover:
- Authentication (401)
- Role-based access control (all 5 roles)
- Query filters (status, project_id)
- Response structure validation
- Seed data verification
"""

import pytest
from fastapi.testclient import TestClient


def login(client: TestClient, email: str, password: str = "123456"):
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, f"Login failed for {email}"


def list_budgets(client: TestClient, **params):
    return client.get("/api/budgets", params=params)


class TestAuthentication:
    def test_unauthenticated_returns_401(self, client: TestClient):
        client.cookies.clear()
        response = list_budgets(client)
        assert response.status_code == 401

    def test_authenticated_owner_returns_200(self, client: TestClient):
        login(client, "owner@agency.com")
        response = list_budgets(client)
        assert response.status_code == 200


class TestRoleBasedAccessControl:
    def test_agency_owner_can_see_all_budgets(self, client: TestClient):
        login(client, "owner@agency.com")
        response = list_budgets(client)
        assert response.status_code == 200
        data = response.json()
        assert len(data["budgets"]) >= 6

    def test_ops_admin_can_see_all_budgets(self, client: TestClient):
        login(client, "ops@agency.com")
        response = list_budgets(client)
        assert response.status_code == 200
        assert len(response.json()["budgets"]) >= 6

    def test_project_manager_sees_only_managed_projects(self, client: TestClient):
        login(client, "pm@agency.com")
        response = list_budgets(client)
        assert response.status_code == 200
        budgets = response.json()["budgets"]
        for b in budgets:
            assert b["projectId"] in ("prj_001", "prj_003")

    def test_team_member_sees_empty_list(self, client: TestClient):
        login(client, "dev@agency.com")
        response = list_budgets(client)
        assert response.status_code == 200
        assert response.json()["budgets"] == []
        assert response.json()["total"] == 0

    def test_client_sees_only_their_budgets(self, client: TestClient):
        login(client, "client@agency.com")
        response = list_budgets(client)
        assert response.status_code == 200
        budgets = response.json()["budgets"]
        for b in budgets:
            assert b["projectId"] == "prj_001"

    def test_client_does_not_see_draft_or_revised(self, client: TestClient):
        login(client, "client@agency.com")
        response = list_budgets(client)
        budgets = response.json()["budgets"]
        for b in budgets:
            assert b["status"] not in ("draft", "revised")


class TestResponseStructure:
    def test_response_has_budgets_key(self, client: TestClient):
        login(client, "owner@agency.com")
        data = list_budgets(client).json()
        assert "budgets" in data
        assert "total" in data
        assert isinstance(data["budgets"], list)

    def test_budget_item_has_required_fields(self, client: TestClient):
        login(client, "owner@agency.com")
        budgets = list_budgets(client).json()["budgets"]
        assert len(budgets) > 0
        budget = budgets[0]
        for field in (
            "id",
            "projectId",
            "projectName",
            "title",
            "description",
            "requestedBy",
            "requestedByName",
            "status",
            "totalAmount",
            "submittedAt",
            "agencyApprovedBy",
            "agencyApprovedByName",
            "agencyApprovedAt",
            "clientApprovedBy",
            "clientApprovedByName",
            "clientApprovedAt",
        ):
            assert field in budget, f"Missing field: {field}"


class TestQueryFilters:
    def test_filter_by_status(self, client: TestClient):
        login(client, "owner@agency.com")
        response = list_budgets(client, status="approved")
        budgets = response.json()["budgets"]
        for b in budgets:
            assert b["status"] == "approved"

    def test_filter_by_project_id(self, client: TestClient):
        login(client, "owner@agency.com")
        response = list_budgets(client, project_id="prj_001")
        budgets = response.json()["budgets"]
        for b in budgets:
            assert b["projectId"] == "prj_001"

    def test_combined_filters(self, client: TestClient):
        login(client, "owner@agency.com")
        response = list_budgets(client, status="approved", project_id="prj_001")
        budgets = response.json()["budgets"]
        for b in budgets:
            assert b["status"] == "approved"
            assert b["projectId"] == "prj_001"


class TestComputedStatus:
    def test_approved_budget_has_approved_status(
        self, client: TestClient, reset_budgets
    ):
        login(client, "owner@agency.com")
        budgets = list_budgets(client).json()["budgets"]
        bud_001 = next((b for b in budgets if b["id"] == "bud_001"), None)
        assert bud_001 is not None
        assert bud_001["status"] == "approved"
        assert bud_001["agencyApprovedBy"] is not None
        assert bud_001["clientApprovedBy"] is not None

    def test_pending_budget_has_pending_status(self, client: TestClient, reset_budgets):
        login(client, "owner@agency.com")
        budgets = list_budgets(client).json()["budgets"]
        bud_004 = next((b for b in budgets if b["id"] == "bud_004"), None)
        assert bud_004 is not None
        assert bud_004["status"] == "pending"
        assert bud_004["agencyApprovedBy"] is None
        assert bud_004["clientApprovedBy"] is None

    def test_agency_approved_budget(self, client: TestClient, reset_budgets):
        login(client, "owner@agency.com")
        budgets = list_budgets(client).json()["budgets"]
        bud_005 = next((b for b in budgets if b["id"] == "bud_005"), None)
        assert bud_005 is not None
        assert bud_005["status"] == "agency_approved"
        assert bud_005["agencyApprovedBy"] is not None


class TestSeedData:
    def test_all_budgets_returned(self, client: TestClient, reset_budgets):
        login(client, "owner@agency.com")
        budgets = list_budgets(client).json()["budgets"]
        budget_ids = {b["id"] for b in budgets}
        assert "bud_001" in budget_ids
        assert "bud_002" in budget_ids
        assert "bud_003" in budget_ids
        assert "bud_004" in budget_ids
        assert "bud_005" in budget_ids
        assert "bud_006" in budget_ids

    def test_budget_amounts_are_positive(self, client: TestClient, reset_budgets):
        login(client, "owner@agency.com")
        budgets = list_budgets(client).json()["budgets"]
        for b in budgets:
            assert b["totalAmount"] > 0

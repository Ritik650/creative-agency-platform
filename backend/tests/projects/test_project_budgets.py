"""
Tests for GET /api/projects/{projectId}/budgets.

Tests cover:
- Authentication (401)
- 404 for missing project
- Role-based access control (all 5 roles)
- Optional query filter: status
- Response structure: budgets array with line items
- Seed data verification for specific projects
"""

import pytest
from fastapi.testclient import TestClient


def login(client: TestClient, email: str, password: str = "123456"):
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, f"Login failed for {email}"


def get_project_budgets(client: TestClient, project_id: str, **params):
    return client.get(f"/api/projects/{project_id}/budgets", params=params)


class TestAuthentication:
    def test_unauthenticated_returns_401(self, client: TestClient):
        client.cookies.clear()
        response = get_project_budgets(client, "prj_001")
        assert response.status_code == 401

    def test_authenticated_owner_returns_200(self, client: TestClient):
        login(client, "owner@agency.com")
        response = get_project_budgets(client, "prj_001")
        assert response.status_code == 200


class TestNotFound:
    def test_nonexistent_project_returns_404(self, client: TestClient):
        login(client, "owner@agency.com")
        response = get_project_budgets(client, "prj_nonexistent")
        assert response.status_code == 404
        assert response.json()["detail"] == "Project not found"


class TestRoleBasedAccessControl:
    def test_agency_owner_can_access_any_project(self, client: TestClient):
        login(client, "owner@agency.com")
        assert get_project_budgets(client, "prj_001").status_code == 200
        assert get_project_budgets(client, "prj_002").status_code == 200

    def test_ops_admin_can_access_any_project(self, client: TestClient):
        login(client, "ops@agency.com")
        assert get_project_budgets(client, "prj_001").status_code == 200

    def test_project_manager_can_access_managed_project(self, client: TestClient):
        login(client, "pm@agency.com")
        assert get_project_budgets(client, "prj_001").status_code == 200

    def test_project_manager_cannot_access_unmanaged_project(self, client: TestClient):
        login(client, "pm@agency.com")
        response = get_project_budgets(client, "prj_002")
        assert response.status_code == 403
        assert "access" in response.json()["detail"].lower()

    def test_team_member_can_access_own_project(self, client: TestClient):
        login(client, "copy@agency.com")
        assert get_project_budgets(client, "prj_001").status_code == 200

    def test_team_member_cannot_access_other_project(self, client: TestClient):
        login(client, "copy@agency.com")
        response = get_project_budgets(client, "prj_003")
        assert response.status_code == 403

    def test_client_can_access_own_project(self, client: TestClient):
        login(client, "client@agency.com")
        assert get_project_budgets(client, "prj_001").status_code == 200

    def test_client_cannot_access_other_project(self, client: TestClient):
        login(client, "client@agency.com")
        response = get_project_budgets(client, "prj_002")
        assert response.status_code == 403


class TestResponseStructure:
    def test_response_has_budgets_key(self, client: TestClient):
        login(client, "owner@agency.com")
        data = get_project_budgets(client, "prj_001").json()
        assert "budgets" in data
        assert isinstance(data["budgets"], list)

    def test_budget_item_has_required_fields(self, client: TestClient):
        login(client, "owner@agency.com")
        budgets = get_project_budgets(client, "prj_001").json()["budgets"]
        assert len(budgets) > 0, "prj_001 should have budgets in seed data"
        budget = budgets[0]
        for field in (
            "id",
            "projectId",
            "title",
            "description",
            "requestedBy",
            "requestedByName",
            "status",
            "lineItems",
            "totalAmount",
            "submittedAt",
        ):
            assert field in budget, f"Missing budget field: {field}"

    def test_line_item_has_required_fields(self, client: TestClient):
        login(client, "owner@agency.com")
        budgets = get_project_budgets(client, "prj_001").json()["budgets"]
        assert len(budgets) > 0, "prj_001 should have budgets in seed data"
        budget = budgets[0]
        assert isinstance(budget["lineItems"], list)
        assert len(budget["lineItems"]) > 0, "Budget should have line items"
        line_item = budget["lineItems"][0]
        for field in ("id", "description", "category", "quantity", "unitCost", "total"):
            assert field in line_item, f"Missing line item field: {field}"

    def test_all_budgets_belong_to_requested_project(self, client: TestClient):
        login(client, "owner@agency.com")
        budgets = get_project_budgets(client, "prj_001").json()["budgets"]
        for budget in budgets:
            assert budget["projectId"] == "prj_001"

    def test_budgets_have_line_items(self, client: TestClient):
        login(client, "owner@agency.com")
        budgets = get_project_budgets(client, "prj_001").json()["budgets"]
        assert len(budgets) > 0
        total_line_items = sum(len(b["lineItems"]) for b in budgets)
        assert total_line_items > 0, "prj_001 budgets should have line items"

    def test_no_server_error_on_valid_request(self, client: TestClient):
        login(client, "owner@agency.com")
        assert get_project_budgets(client, "prj_001").status_code < 500


class TestQueryFilters:
    def test_filter_by_status_returns_only_matching_budgets(self, client: TestClient):
        login(client, "owner@agency.com")
        budgets = get_project_budgets(client, "prj_001", status="approved").json()[
            "budgets"
        ]
        for budget in budgets:
            assert budget["status"] == "approved"

    def test_filter_by_status_pending(self, client: TestClient):
        login(client, "owner@agency.com")
        budgets = get_project_budgets(client, "prj_002", status="pending").json()[
            "budgets"
        ]
        for budget in budgets:
            assert budget["status"] == "pending"

    def test_nonexistent_status_returns_empty_budgets(self, client: TestClient):
        login(client, "owner@agency.com")
        budgets = get_project_budgets(
            client, "prj_001", status="nonexistent_status"
        ).json()["budgets"]
        assert budgets == []


class TestSeedData:
    def test_prj_001_has_expected_budgets(self, client: TestClient, reset_budgets):
        login(client, "owner@agency.com")
        budgets = get_project_budgets(client, "prj_001").json()["budgets"]
        assert len(budgets) == 2
        budget_ids = {b["id"] for b in budgets}
        assert "bud_001" in budget_ids
        assert "bud_002" in budget_ids

    def test_prj_002_has_expected_budgets(self, client: TestClient, reset_budgets):
        login(client, "owner@agency.com")
        budgets = get_project_budgets(client, "prj_002").json()["budgets"]
        assert len(budgets) == 2

    def test_approved_budget_has_approval_fields(
        self, client: TestClient, reset_budgets
    ):
        login(client, "owner@agency.com")
        budgets = get_project_budgets(client, "prj_001").json()["budgets"]
        bud_001 = next((b for b in budgets if b["id"] == "bud_001"), None)
        assert bud_001 is not None
        assert bud_001["status"] == "approved"
        assert bud_001["agencyApprovedBy"] is not None
        assert bud_001["agencyApprovedAt"] is not None
        assert bud_001["clientApprovedBy"] is not None
        assert bud_001["clientApprovedAt"] is not None

    def test_pending_budget_has_no_approval_fields(
        self, client: TestClient, reset_budgets
    ):
        login(client, "owner@agency.com")
        budgets = get_project_budgets(client, "prj_002").json()["budgets"]
        bud_004 = next((b for b in budgets if b["id"] == "bud_004"), None)
        assert bud_004 is not None
        assert bud_004["status"] == "pending"
        assert bud_004["agencyApprovedBy"] is None
        assert bud_004["clientApprovedBy"] is None

    def test_line_items_total_does_not_exceed_budget_total(
        self, client: TestClient, reset_budgets
    ):
        login(client, "owner@agency.com")
        budgets = get_project_budgets(client, "prj_001").json()["budgets"]
        for budget in budgets:
            line_items_total = sum(li["total"] for li in budget["lineItems"])
            assert line_items_total <= budget["totalAmount"] + 0.01

    def test_all_line_items_have_positive_values(
        self, client: TestClient, reset_budgets
    ):
        login(client, "owner@agency.com")
        budgets = get_project_budgets(client, "prj_001").json()["budgets"]
        for budget in budgets:
            for li in budget["lineItems"]:
                assert li["quantity"] > 0
                assert li["unitCost"] > 0
                assert li["total"] > 0

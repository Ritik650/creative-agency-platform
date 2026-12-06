"""
Tests for POST /api/budgets/{budget_id}/approve and /api/budgets/{budget_id}/reject.

Tests cover:
- Authentication (401)
- 404 for non-existent budget
- Role-based access control
- Status transitions

Budget IDs used:
- bud_001: approved (prj_001, cli_001, usr_009/client@agency.com)
- bud_002: approved (prj_001, cli_001, usr_009/client@agency.com)
- bud_003: approved (prj_002, cli_002, usr_010/client2@agency.com)
- bud_004: pending (prj_002, cli_002, usr_010/client2@agency.com)
- bud_005: approved (prj_003, cli_003, usr_017)
- bud_006: pending (prj_004, cli_004, no client user)

Strategy: Use bud_006 for agency approval tests, bud_004 for client/reject tests
"""

import pytest
from fastapi.testclient import TestClient


def login(client: TestClient, email: str, password: str = "123456"):
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, f"Login failed for {email}"


def approve_budget(client: TestClient, budget_id: str, notes: str = ""):
    body = {}
    if notes:
        body["notes"] = notes
    return client.post(f"/api/budgets/{budget_id}/approve", json=body)


def reject_budget(client: TestClient, budget_id: str, reason: str):
    return client.post(f"/api/budgets/{budget_id}/reject", json={"reason": reason})


class TestApproveAuthentication:
    def test_unauthenticated_approve_returns_401(
        self, client: TestClient, reset_budgets
    ):
        client.cookies.clear()
        response = approve_budget(client, "bud_006")
        assert response.status_code == 401

    def test_authenticated_approve_returns_200(self, client: TestClient, reset_budgets):
        login(client, "owner@agency.com")
        response = approve_budget(client, "bud_006")
        assert response.status_code == 200


class TestRejectAuthentication:
    def test_unauthenticated_reject_returns_401(
        self, client: TestClient, reset_budgets
    ):
        client.cookies.clear()
        response = reject_budget(client, "bud_004", "Not good")
        assert response.status_code == 401


class TestApproveNotFound:
    def test_nonexistent_budget_returns_404(self, client: TestClient, reset_budgets):
        login(client, "owner@agency.com")
        response = approve_budget(client, "bud_nonexistent")
        assert response.status_code == 404


class TestRejectNotFound:
    def test_nonexistent_budget_returns_404(self, client: TestClient, reset_budgets):
        login(client, "owner@agency.com")
        response = reject_budget(client, "bud_nonexistent", "Not good")
        assert response.status_code == 404


class TestApproveRoleBasedAccessControl:
    def test_agency_owner_can_approve_pending_budget(
        self, client: TestClient, reset_budgets
    ):
        login(client, "owner@agency.com")
        response = approve_budget(client, "bud_004")
        assert response.status_code == 200

    def test_ops_admin_can_approve(self, client: TestClient, reset_budgets):
        login(client, "ops@agency.com")
        response = approve_budget(client, "bud_006")
        assert response.status_code == 200

    def test_project_manager_cannot_approve(self, client: TestClient, reset_budgets):
        login(client, "pm@agency.com")
        response = approve_budget(client, "bud_001")
        assert response.status_code == 403

    def test_team_member_cannot_approve(self, client: TestClient, reset_budgets):
        login(client, "dev@agency.com")
        response = approve_budget(client, "bud_001")
        assert response.status_code == 403


class TestRejectRoleBasedAccessControl:
    def test_agency_owner_can_reject(self, client: TestClient, reset_budgets):
        login(client, "owner@agency.com")
        response = reject_budget(client, "bud_006", "Not approved")
        assert response.status_code == 200

    def test_client_can_reject_own_budget(self, client: TestClient, reset_budgets):
        login(client, "client2@agency.com")
        response = reject_budget(client, "bud_004", "Not what we wanted")
        assert response.status_code == 200


class TestApproveResponse:
    def test_approve_returns_success(self, client: TestClient, reset_budgets):
        login(client, "owner@agency.com")
        response = approve_budget(client, "bud_006")
        data = response.json()
        assert data["success"] is True
        assert "message" in data
        assert "newStatus" in data


class TestRejectResponse:
    def test_reject_returns_success(self, client: TestClient, reset_budgets):
        login(client, "owner@agency.com")
        response = reject_budget(client, "bud_004", "Reason")
        data = response.json()
        assert data["success"] is True
        assert "message" in data


class TestApproveStatusTransitions:
    def test_agency_approve_sets_agency_approved(
        self, client: TestClient, reset_budgets
    ):
        login(client, "owner@agency.com")
        response = approve_budget(client, "bud_006")
        data = response.json()
        assert data["newStatus"] == "agency_approved"

    def test_approve_already_approved_budget_returns_200(
        self, client: TestClient, reset_budgets
    ):
        login(client, "owner@agency.com")
        response = approve_budget(client, "bud_001")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True


class TestRejectStatusTransitions:
    def test_reject_sets_rejected_status(self, client: TestClient, reset_budgets):
        login(client, "owner@agency.com")
        response = reject_budget(client, "bud_006", "Bad budget")
        assert response.status_code == 200

        client.cookies.clear()
        login(client, "owner@agency.com")
        detail = client.get("/api/budgets/bud_006").json()
        assert detail["status"] == "rejected"


class TestCannotApproveRejected:
    def test_cannot_approve_rejected_budget(self, client: TestClient, reset_budgets):
        login(client, "owner@agency.com")
        reject_budget(client, "bud_004", "Bad")

        client.cookies.clear()
        login(client, "owner@agency.com")
        response = approve_budget(client, "bud_004")
        assert response.status_code == 400


class TestCannotRejectDraft:
    def test_cannot_reject_draft_budget(self, client: TestClient, reset_budgets):
        login(client, "owner@agency.com")
        budgets = client.get("/api/budgets").json()["budgets"]
        draft_budget = next((b for b in budgets if b["status"] == "draft"), None)
        if draft_budget:
            response = reject_budget(client, draft_budget["id"], "Bad")
            assert response.status_code == 400

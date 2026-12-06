"""
Tests for POST /api/expenses/{expense_id}/dispute.

Tests cover:
- Authentication (401)
- 404 for missing expense
- Role-based access control
- State transitions (submitted -> disputed)
- Error for already disputed
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def login(email: str, password: str = "123456"):
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, f"Login failed for {email}"


def create_expense(project_id: str = "prj_001") -> str:
    response = client.post(
        "/api/expenses",
        json={
            "projectId": project_id,
            "title": "Test Expense",
            "category": "software",
            "amount": 1000,
            "date": "2026-01-15",
        },
    )
    assert response.status_code == 200
    return response.json()["id"]


def dispute_expense(expense_id: str):
    return client.post(f"/api/expenses/{expense_id}/dispute")


class TestAuthentication:
    def test_unauthenticated_returns_401(self):
        client.cookies.clear()
        response = dispute_expense("exp_001")
        assert response.status_code == 401

    def test_authenticated_returns_not_401(self):
        login("owner@agency.com")
        expense_id = create_expense()
        response = dispute_expense(expense_id)
        assert response.status_code != 401
        client.cookies.clear()


class TestNotFound:
    def test_nonexistent_expense_returns_404(self):
        login("owner@agency.com")
        response = dispute_expense("exp_nonexistent")
        assert response.status_code == 404
        assert response.json()["detail"] == "Expense not found"
        client.cookies.clear()


class TestRoleBasedAccessControl:
    def test_agency_owner_can_dispute(self):
        login("owner@agency.com")
        expense_id = create_expense()
        response = dispute_expense(expense_id)
        assert response.status_code == 200
        client.cookies.clear()

    def test_ops_admin_can_dispute(self):
        login("ops@agency.com")
        expense_id = create_expense()
        response = dispute_expense(expense_id)
        assert response.status_code == 200
        client.cookies.clear()

    def test_project_manager_can_dispute_own_project(self):
        login("pm@agency.com")
        expense_id = create_expense("prj_001")
        response = dispute_expense(expense_id)
        assert response.status_code == 200
        client.cookies.clear()

    def test_project_manager_cannot_dispute_other_project(self):
        login("owner@agency.com")
        expense_id = create_expense("prj_002")
        client.cookies.clear()

        login("pm@agency.com")
        response = dispute_expense(expense_id)
        assert response.status_code == 403
        client.cookies.clear()

    def test_team_member_cannot_dispute(self):
        login("dev@agency.com")
        expense_id = create_expense()
        response = dispute_expense(expense_id)
        assert response.status_code == 403
        client.cookies.clear()

    def test_client_cannot_dispute(self):
        login("client@agency.com")
        expense_id = create_expense()
        response = dispute_expense(expense_id)
        assert response.status_code == 403
        client.cookies.clear()


class TestStateTransitions:
    def test_submitted_can_be_disputed(self):
        login("owner@agency.com")
        expense_id = create_expense()
        response = dispute_expense(expense_id)
        assert response.status_code == 200
        data = response.json()
        assert data["newStatus"] == "disputed"
        client.cookies.clear()

    def test_already_disputed_returns_400(self):
        login("owner@agency.com")
        expense_id = create_expense()
        dispute_expense(expense_id)
        response = dispute_expense(expense_id)
        assert response.status_code == 400
        assert "already disputed" in response.json()["detail"].lower()
        client.cookies.clear()

    def test_cannot_dispute_verified_expense(self):
        login("owner@agency.com")
        expense_id = create_expense()
        client.post(f"/api/expenses/{expense_id}/verify")
        response = dispute_expense(expense_id)
        assert response.status_code == 400
        assert "verified" in response.json()["detail"].lower()
        client.cookies.clear()


class TestResponseStructure:
    def test_response_has_required_fields(self):
        login("owner@agency.com")
        expense_id = create_expense()
        response = dispute_expense(expense_id)
        assert response.status_code == 200
        data = response.json()
        for field in ("success", "message", "expenseId", "newStatus"):
            assert field in data, f"Missing field: {field}"
        client.cookies.clear()

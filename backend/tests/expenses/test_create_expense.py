"""
Tests for POST /api/expenses.

Tests cover:
- Authentication (401)
- 404 for missing project
- Role-based access control
- Validation errors
- Successful creation
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def login(email: str, password: str = "123456"):
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, f"Login failed for {email}"
    return res


def create_expense(data: dict):
    return client.post("/api/expenses", json=data)


class TestAuthentication:
    def test_unauthenticated_returns_401(self):
        client.cookies.clear()
        response = create_expense(
            {
                "projectId": "prj_001",
                "title": "Test Expense",
                "category": "software",
                "amount": 1000,
                "date": "2026-01-15",
            }
        )
        assert response.status_code == 401

    def test_authenticated_returns_not_401(self):
        login("owner@agency.com")
        response = create_expense(
            {
                "projectId": "prj_001",
                "title": "Test Expense",
                "category": "software",
                "amount": 1000,
                "date": "2026-01-15",
            }
        )
        assert response.status_code != 401
        client.cookies.clear()


class TestNotFound:
    def test_nonexistent_project_returns_404(self):
        login("owner@agency.com")
        response = create_expense(
            {
                "projectId": "prj_nonexistent",
                "title": "Test Expense",
                "category": "software",
                "amount": 1000,
                "date": "2026-01-15",
            }
        )
        assert response.status_code == 404
        assert response.json()["detail"] == "Project not found"
        client.cookies.clear()


class TestRoleBasedAccessControl:
    def test_agency_owner_can_create_expense(self):
        login("owner@agency.com")
        response = create_expense(
            {
                "projectId": "prj_001",
                "title": "Owner Expense",
                "category": "software",
                "amount": 1000,
                "date": "2026-01-15",
            }
        )
        assert response.status_code == 200
        client.cookies.clear()

    def test_ops_admin_can_create_expense(self):
        login("ops@agency.com")
        response = create_expense(
            {
                "projectId": "prj_001",
                "title": "Ops Expense",
                "category": "software",
                "amount": 1000,
                "date": "2026-01-15",
            }
        )
        assert response.status_code == 200
        client.cookies.clear()

    def test_project_manager_can_create_expense_for_managed_project(self):
        login("pm@agency.com")
        response = create_expense(
            {
                "projectId": "prj_001",
                "title": "PM Expense",
                "category": "software",
                "amount": 1000,
                "date": "2026-01-15",
            }
        )
        assert response.status_code == 200
        client.cookies.clear()

    def test_project_manager_cannot_create_expense_for_unmanaged_project(self):
        login("pm@agency.com")
        response = create_expense(
            {
                "projectId": "prj_002",
                "title": "PM Expense",
                "category": "software",
                "amount": 1000,
                "date": "2026-01-15",
            }
        )
        assert response.status_code == 403
        client.cookies.clear()

    def test_team_member_can_create_expense_for_own_project(self):
        login("dev@agency.com")
        response = create_expense(
            {
                "projectId": "prj_001",
                "title": "Dev Expense",
                "category": "software",
                "amount": 1000,
                "date": "2026-01-15",
            }
        )
        assert response.status_code == 200
        client.cookies.clear()

    def test_team_member_cannot_create_expense_for_other_project(self):
        login("dev@agency.com")
        response = create_expense(
            {
                "projectId": "prj_002",
                "title": "Dev Expense",
                "category": "software",
                "amount": 1000,
                "date": "2026-01-15",
            }
        )
        assert response.status_code == 403
        client.cookies.clear()

    def test_client_can_create_expense_for_own_project(self):
        login("client@agency.com")
        response = create_expense(
            {
                "projectId": "prj_001",
                "title": "Client Expense",
                "category": "software",
                "amount": 1000,
                "date": "2026-01-15",
            }
        )
        assert response.status_code == 200
        client.cookies.clear()

    def test_client_cannot_create_expense_for_other_project(self):
        login("client@agency.com")
        response = create_expense(
            {
                "projectId": "prj_002",
                "title": "Client Expense",
                "category": "software",
                "amount": 1000,
                "date": "2026-01-15",
            }
        )
        assert response.status_code == 403
        client.cookies.clear()


class TestValidation:
    def test_invalid_category_returns_400(self):
        login("owner@agency.com")
        response = create_expense(
            {
                "projectId": "prj_001",
                "title": "Test Expense",
                "category": "invalid_category",
                "amount": 1000,
                "date": "2026-01-15",
            }
        )
        assert response.status_code == 400
        assert "Invalid category" in response.json()["detail"]
        client.cookies.clear()

    def test_valid_categories_accepted(self):
        login("owner@agency.com")
        valid_categories = [
            "design",
            "development",
            "production",
            "strategy",
            "materials",
            "software",
            "travel",
            "other",
        ]
        for cat in valid_categories:
            response = create_expense(
                {
                    "projectId": "prj_001",
                    "title": f"Test {cat}",
                    "category": cat,
                    "amount": 100,
                    "date": "2026-01-15",
                }
            )
            assert response.status_code == 200, f"Failed for category: {cat}"
        client.cookies.clear()


class TestResponseStructure:
    def test_response_has_required_fields(self):
        login("owner@agency.com")
        response = create_expense(
            {
                "projectId": "prj_001",
                "title": "Test Expense",
                "category": "software",
                "amount": 15000,
                "date": "2026-01-15",
                "notes": "Test notes",
            }
        )
        assert response.status_code == 200
        data = response.json()
        for field in (
            "id",
            "projectId",
            "title",
            "category",
            "amount",
            "date",
            "recordedBy",
            "recordedByName",
            "status",
            "notes",
        ):
            assert field in data, f"Missing field: {field}"
        client.cookies.clear()

    def test_created_expense_has_submitted_status(self):
        login("owner@agency.com")
        response = create_expense(
            {
                "projectId": "prj_001",
                "title": "Test Expense",
                "category": "software",
                "amount": 1000,
                "date": "2026-01-15",
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "submitted"
        client.cookies.clear()

    def test_expense_id_starts_with_exp(self):
        login("owner@agency.com")
        response = create_expense(
            {
                "projectId": "prj_001",
                "title": "Test Expense",
                "category": "software",
                "amount": 1000,
                "date": "2026-01-15",
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert data["id"].startswith("exp_")
        client.cookies.clear()

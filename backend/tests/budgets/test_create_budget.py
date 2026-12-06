"""
Tests for POST /api/budgets.

Tests cover:
- Authentication (401)
- 404 for missing project
- Role-based access control
- Validation errors
- Successful creation
"""

import pytest
from fastapi.testclient import TestClient


def login(client: TestClient, email: str, password: str = "123456"):
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, f"Login failed for {email}"


def create_budget(client: TestClient, data: dict):
    return client.post("/api/budgets", json=data)


class TestAuthentication:
    def test_unauthenticated_returns_401(self, client: TestClient):
        client.cookies.clear()
        response = create_budget(
            client,
            {
                "projectId": "prj_001",
                "title": "Test Budget",
                "description": "Test budget description",
                "lineItems": [
                    {
                        "description": "Design work",
                        "category": "design",
                        "quantity": 1,
                        "unitCost": 10000,
                    }
                ],
            },
        )
        assert response.status_code == 401

    def test_authenticated_returns_not_401(self, client: TestClient):
        login(client, "owner@agency.com")
        response = create_budget(
            client,
            {
                "projectId": "prj_001",
                "title": "Test Budget",
                "description": "Test budget description",
                "lineItems": [
                    {
                        "description": "Design work",
                        "category": "design",
                        "quantity": 1,
                        "unitCost": 10000,
                    }
                ],
            },
        )
        assert response.status_code != 401
        client.cookies.clear()


class TestNotFound:
    def test_nonexistent_project_returns_404(self, client: TestClient):
        login(client, "owner@agency.com")
        response = create_budget(
            client,
            {
                "projectId": "prj_nonexistent",
                "title": "Test Budget",
                "description": "Test budget description",
                "lineItems": [
                    {
                        "description": "Design work",
                        "category": "design",
                        "quantity": 1,
                        "unitCost": 10000,
                    }
                ],
            },
        )
        assert response.status_code == 404
        assert response.json()["detail"] == "Project not found"
        client.cookies.clear()


class TestRoleBasedAccessControl:
    def test_agency_owner_can_create_budget(self, client: TestClient):
        login(client, "owner@agency.com")
        response = create_budget(
            client,
            {
                "projectId": "prj_001",
                "title": "Owner Budget",
                "description": "Test budget",
                "lineItems": [
                    {
                        "description": "Design",
                        "category": "design",
                        "quantity": 1,
                        "unitCost": 10000,
                    }
                ],
            },
        )
        assert response.status_code == 200
        client.cookies.clear()

    def test_ops_admin_can_create_budget(self, client: TestClient):
        login(client, "ops@agency.com")
        response = create_budget(
            client,
            {
                "projectId": "prj_001",
                "title": "Ops Budget",
                "description": "Test budget",
                "lineItems": [
                    {
                        "description": "Design",
                        "category": "design",
                        "quantity": 1,
                        "unitCost": 10000,
                    }
                ],
            },
        )
        assert response.status_code == 200
        client.cookies.clear()

    def test_project_manager_can_create_budget_for_managed_project(
        self, client: TestClient
    ):
        login(client, "pm@agency.com")
        response = create_budget(
            client,
            {
                "projectId": "prj_001",
                "title": "PM Budget",
                "description": "Test budget",
                "lineItems": [
                    {
                        "description": "Design",
                        "category": "design",
                        "quantity": 1,
                        "unitCost": 10000,
                    }
                ],
            },
        )
        assert response.status_code == 200
        client.cookies.clear()

    def test_project_manager_cannot_create_budget_for_unmanaged_project(
        self, client: TestClient
    ):
        login(client, "pm@agency.com")
        response = create_budget(
            client,
            {
                "projectId": "prj_002",
                "title": "PM Budget",
                "description": "Test budget",
                "lineItems": [
                    {
                        "description": "Design",
                        "category": "design",
                        "quantity": 1,
                        "unitCost": 10000,
                    }
                ],
            },
        )
        assert response.status_code == 403
        client.cookies.clear()

    def test_team_member_cannot_create_budget(self, client: TestClient):
        login(client, "dev@agency.com")
        response = create_budget(
            client,
            {
                "projectId": "prj_001",
                "title": "Dev Budget",
                "description": "Test budget",
                "lineItems": [
                    {
                        "description": "Design",
                        "category": "design",
                        "quantity": 1,
                        "unitCost": 10000,
                    }
                ],
            },
        )
        assert response.status_code == 403
        client.cookies.clear()

    def test_client_cannot_create_budget(self, client: TestClient):
        login(client, "client@agency.com")
        response = create_budget(
            client,
            {
                "projectId": "prj_001",
                "title": "Client Budget",
                "description": "Test budget",
                "lineItems": [
                    {
                        "description": "Design",
                        "category": "design",
                        "quantity": 1,
                        "unitCost": 10000,
                    }
                ],
            },
        )
        assert response.status_code == 403
        client.cookies.clear()


class TestValidation:
    def test_invalid_category_returns_400(self, client: TestClient):
        login(client, "owner@agency.com")
        response = create_budget(
            client,
            {
                "projectId": "prj_001",
                "title": "Test Budget",
                "description": "Test budget",
                "lineItems": [
                    {
                        "description": "Work",
                        "category": "invalid_category",
                        "quantity": 1,
                        "unitCost": 10000,
                    }
                ],
            },
        )
        assert response.status_code == 400
        assert "Invalid category" in response.json()["detail"]
        client.cookies.clear()

    def test_valid_categories_accepted(self, client: TestClient):
        login(client, "owner@agency.com")
        valid_categories = [
            "design",
            "development",
            "production",
            "strategy",
            "materials",
            "software",
            "other",
        ]
        for cat in valid_categories:
            response = create_budget(
                client,
                {
                    "projectId": "prj_001",
                    "title": f"Test {cat}",
                    "description": "Test budget",
                    "lineItems": [
                        {
                            "description": f"{cat} work",
                            "category": cat,
                            "quantity": 1,
                            "unitCost": 1000,
                        }
                    ],
                },
            )
            assert response.status_code == 200, f"Failed for category: {cat}"
        client.cookies.clear()


class TestResponseStructure:
    def test_response_has_required_fields(self, client: TestClient):
        login(client, "owner@agency.com")
        response = create_budget(
            client,
            {
                "projectId": "prj_001",
                "title": "Test Budget",
                "description": "Test budget description",
                "lineItems": [
                    {
                        "description": "Design work",
                        "category": "design",
                        "quantity": 2,
                        "unitCost": 15000,
                    }
                ],
                "notes": "Test notes",
            },
        )
        assert response.status_code == 200
        data = response.json()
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
            "notes",
        ):
            assert field in data, f"Missing field: {field}"
        client.cookies.clear()

    def test_created_budget_has_pending_status(self, client: TestClient):
        login(client, "owner@agency.com")
        response = create_budget(
            client,
            {
                "projectId": "prj_001",
                "title": "Test Budget",
                "description": "Test budget",
                "lineItems": [
                    {
                        "description": "Design",
                        "category": "design",
                        "quantity": 1,
                        "unitCost": 10000,
                    }
                ],
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "pending"
        client.cookies.clear()

    def test_budget_id_starts_with_bud(self, client: TestClient):
        login(client, "owner@agency.com")
        response = create_budget(
            client,
            {
                "projectId": "prj_001",
                "title": "Test Budget",
                "description": "Test budget",
                "lineItems": [
                    {
                        "description": "Design",
                        "category": "design",
                        "quantity": 1,
                        "unitCost": 10000,
                    }
                ],
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["id"].startswith("bud_")
        client.cookies.clear()

    def test_line_items_have_required_fields(self, client: TestClient):
        login(client, "owner@agency.com")
        response = create_budget(
            client,
            {
                "projectId": "prj_001",
                "title": "Test Budget",
                "description": "Test budget",
                "lineItems": [
                    {
                        "description": "Design work",
                        "category": "design",
                        "quantity": 2,
                        "unitCost": 15000,
                    }
                ],
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data["lineItems"], list)
        assert len(data["lineItems"]) == 1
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
        client.cookies.clear()

    def test_total_is_calculated_correctly(self, client: TestClient):
        login(client, "owner@agency.com")
        response = create_budget(
            client,
            {
                "projectId": "prj_001",
                "title": "Test Budget",
                "description": "Test budget",
                "lineItems": [
                    {
                        "description": "Design",
                        "category": "design",
                        "quantity": 2,
                        "unitCost": 15000,
                    },
                    {
                        "description": "Development",
                        "category": "development",
                        "quantity": 3,
                        "unitCost": 20000,
                    },
                ],
            },
        )
        assert response.status_code == 200
        data = response.json()
        expected_total = 2 * 15000 + 3 * 20000
        assert abs(data["totalAmount"] - expected_total) < 0.01
        line_items_total = sum(li["total"] for li in data["lineItems"])
        assert abs(line_items_total - expected_total) < 0.01
        client.cookies.clear()


class TestMultipleLineItems:
    def test_multiple_line_items_created(self, client: TestClient):
        login(client, "owner@agency.com")
        response = create_budget(
            client,
            {
                "projectId": "prj_001",
                "title": "Multi-Item Budget",
                "description": "Budget with multiple items",
                "lineItems": [
                    {
                        "description": "Research",
                        "category": "strategy",
                        "quantity": 1,
                        "unitCost": 50000,
                    },
                    {
                        "description": "UI Design",
                        "category": "design",
                        "quantity": 10,
                        "unitCost": 8000,
                    },
                    {
                        "description": "Frontend Dev",
                        "category": "development",
                        "quantity": 5,
                        "unitCost": 12000,
                    },
                    {
                        "description": "Testing",
                        "category": "other",
                        "quantity": 3,
                        "unitCost": 5000,
                    },
                ],
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data["lineItems"]) == 4
        client.cookies.clear()

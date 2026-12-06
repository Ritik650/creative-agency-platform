"""
Tests for POST /api/milestones.

Tests cover:
- Authentication (401)
- Role-based access control (all 5 roles)
- Validation errors
- Successful creation
"""

import pytest
from fastapi.testclient import TestClient


def login(client: TestClient, email: str, password: str = "123456"):
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, f"Login failed for {email}"


def create_milestone(client: TestClient, data: dict):
    return client.post("/api/milestones/", json=data)


class TestAuthentication:
    def test_unauthenticated_returns_401(self, client: TestClient):
        client.cookies.clear()
        response = create_milestone(
            client,
            {
                "projectId": "prj_001",
                "title": "Test Milestone",
                "dueDate": "2026-04-01",
                "status": "pending",
                "order": 1,
            },
        )
        assert response.status_code == 401

    def test_authenticated_returns_201(self, client: TestClient):
        login(client, "owner@agency.com")
        response = create_milestone(
            client,
            {
                "projectId": "prj_001",
                "title": "Test Milestone",
                "dueDate": "2026-04-01",
                "status": "pending",
                "order": 99,
            },
        )
        assert response.status_code == 201
        client.cookies.clear()


class TestRoleBasedAccessControl:
    def test_agency_owner_can_create_milestone(self, client: TestClient):
        login(client, "owner@agency.com")
        response = create_milestone(
            client,
            {
                "projectId": "prj_001",
                "title": "Owner Milestone",
                "dueDate": "2026-04-01",
                "status": "pending",
                "order": 100,
            },
        )
        assert response.status_code == 201
        client.cookies.clear()

    def test_ops_admin_can_create_milestone(self, client: TestClient):
        login(client, "ops@agency.com")
        response = create_milestone(
            client,
            {
                "projectId": "prj_001",
                "title": "Ops Milestone",
                "dueDate": "2026-04-01",
                "status": "pending",
                "order": 101,
            },
        )
        assert response.status_code == 201
        client.cookies.clear()

    def test_project_manager_can_create_in_managed_project(self, client: TestClient):
        login(client, "pm@agency.com")
        response = create_milestone(
            client,
            {
                "projectId": "prj_001",
                "title": "PM Milestone",
                "dueDate": "2026-04-01",
                "status": "pending",
                "order": 102,
            },
        )
        assert response.status_code == 201
        client.cookies.clear()

    def test_project_manager_cannot_create_in_unmanaged_project(
        self, client: TestClient
    ):
        login(client, "pm@agency.com")
        response = create_milestone(
            client,
            {
                "projectId": "prj_002",
                "title": "PM Milestone",
                "dueDate": "2026-04-01",
                "status": "pending",
                "order": 103,
            },
        )
        assert response.status_code == 403
        client.cookies.clear()

    def test_team_member_cannot_create_milestone(self, client: TestClient):
        login(client, "copy@agency.com")
        response = create_milestone(
            client,
            {
                "projectId": "prj_001",
                "title": "Team Member Milestone",
                "dueDate": "2026-04-01",
                "status": "pending",
                "order": 104,
            },
        )
        assert response.status_code == 403
        client.cookies.clear()

    def test_client_cannot_create_milestone(self, client: TestClient):
        login(client, "client@agency.com")
        response = create_milestone(
            client,
            {
                "projectId": "prj_001",
                "title": "Client Milestone",
                "dueDate": "2026-04-01",
                "status": "pending",
                "order": 105,
            },
        )
        assert response.status_code == 403
        client.cookies.clear()


class TestValidation:
    def test_missing_project_id_returns_422(self, client: TestClient):
        login(client, "owner@agency.com")
        response = create_milestone(
            client,
            {
                "title": "Test Milestone",
                "dueDate": "2026-04-01",
                "status": "pending",
                "order": 1,
            },
        )
        assert response.status_code == 422
        client.cookies.clear()

    def test_missing_title_returns_422(self, client: TestClient):
        login(client, "owner@agency.com")
        response = create_milestone(
            client,
            {
                "projectId": "prj_001",
                "dueDate": "2026-04-01",
                "status": "pending",
                "order": 1,
            },
        )
        assert response.status_code == 422
        client.cookies.clear()

    def test_missing_due_date_returns_422(self, client: TestClient):
        login(client, "owner@agency.com")
        response = create_milestone(
            client,
            {
                "projectId": "prj_001",
                "title": "Test Milestone",
                "status": "pending",
                "order": 1,
            },
        )
        assert response.status_code == 422
        client.cookies.clear()

    def test_missing_order_returns_422(self, client: TestClient):
        login(client, "owner@agency.com")
        response = create_milestone(
            client,
            {
                "projectId": "prj_001",
                "title": "Test Milestone",
                "dueDate": "2026-04-01",
                "status": "pending",
            },
        )
        assert response.status_code == 422
        client.cookies.clear()

    def test_invalid_status_returns_422(self, client: TestClient):
        login(client, "owner@agency.com")
        response = create_milestone(
            client,
            {
                "projectId": "prj_001",
                "title": "Test Milestone",
                "dueDate": "2026-04-01",
                "status": "invalid_status",
                "order": 1,
            },
        )
        assert response.status_code == 422
        client.cookies.clear()

    def test_invalid_order_zero_returns_422(self, client: TestClient):
        login(client, "owner@agency.com")
        response = create_milestone(
            client,
            {
                "projectId": "prj_001",
                "title": "Test Milestone",
                "dueDate": "2026-04-01",
                "status": "pending",
                "order": 0,
            },
        )
        assert response.status_code == 422
        client.cookies.clear()

    def test_invalid_order_negative_returns_422(self, client: TestClient):
        login(client, "owner@agency.com")
        response = create_milestone(
            client,
            {
                "projectId": "prj_001",
                "title": "Test Milestone",
                "dueDate": "2026-04-01",
                "status": "pending",
                "order": -1,
            },
        )
        assert response.status_code == 422
        client.cookies.clear()

    def test_nonexistent_project_returns_404(self, client: TestClient):
        login(client, "owner@agency.com")
        response = create_milestone(
            client,
            {
                "projectId": "prj_nonexistent",
                "title": "Test Milestone",
                "dueDate": "2026-04-01",
                "status": "pending",
                "order": 1,
            },
        )
        assert response.status_code == 404
        client.cookies.clear()


class TestSuccessfulCreation:
    def test_response_has_required_fields(self, client: TestClient):
        login(client, "owner@agency.com")
        response = create_milestone(
            client,
            {
                "projectId": "prj_001",
                "title": "New Milestone",
                "description": "Test description",
                "dueDate": "2026-04-15",
                "status": "pending",
                "order": 200,
            },
        )
        assert response.status_code == 201
        data = response.json()
        for field in [
            "id",
            "projectId",
            "title",
            "description",
            "dueDate",
            "status",
            "order",
        ]:
            assert field in data, f"Missing field: {field}"
        client.cookies.clear()

    def test_returns_correct_data(self, client: TestClient):
        login(client, "owner@agency.com")
        response = create_milestone(
            client,
            {
                "projectId": "prj_001",
                "title": "Correct Data Milestone",
                "description": "Testing correct data",
                "dueDate": "2026-05-01",
                "status": "in_progress",
                "order": 201,
            },
        )
        assert response.status_code == 201
        data = response.json()
        assert data["projectId"] == "prj_001"
        assert data["title"] == "Correct Data Milestone"
        assert data["description"] == "Testing correct data"
        assert data["dueDate"] == "2026-05-01"
        assert data["status"] == "in_progress"
        assert data["order"] == 201
        assert data["id"].startswith("ms_")
        client.cookies.clear()

    def test_default_status_is_pending(self, client: TestClient):
        login(client, "owner@agency.com")
        response = create_milestone(
            client,
            {
                "projectId": "prj_001",
                "title": "Default Status Milestone",
                "dueDate": "2026-04-01",
                "order": 202,
            },
        )
        assert response.status_code == 201
        data = response.json()
        assert data["status"] == "pending"
        client.cookies.clear()

    def test_all_valid_statuses_work(self, client: TestClient):
        login(client, "owner@agency.com")
        statuses = ["pending", "in_progress", "completed", "overdue"]
        for i, status in enumerate(statuses):
            response = create_milestone(
                client,
                {
                    "projectId": "prj_001",
                    "title": f"Status Test {status}",
                    "dueDate": "2026-04-01",
                    "status": status,
                    "order": 210 + i,
                },
            )
            assert response.status_code == 201
            assert response.json()["status"] == status
        client.cookies.clear()

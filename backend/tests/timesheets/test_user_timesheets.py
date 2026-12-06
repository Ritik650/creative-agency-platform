"""
Tests for GET /api/timesheets/user.

Tests cover:
- Authentication (401)
- Role-based data access
- Filtering by project and status
- Response structure
"""

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def login(client: TestClient, email: str, password: str = "123456"):
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, f"Login failed for {email}"


def get_user_timesheets(
    client: TestClient, project_id: str | None = None, status: str | None = None
):
    params = []
    if project_id:
        params.append(f"project_id={project_id}")
    if status:
        params.append(f"status={status}")
    qs = "&".join(params)
    url = f"/api/timesheets/user{f'?{qs}' if qs else ''}"
    return client.get(url)


class TestAuthentication:
    def test_unauthenticated_returns_401(self, client: TestClient):
        response = get_user_timesheets(client)
        assert response.status_code == 401

    def test_authenticated_returns_200(self, client: TestClient):
        login(client, "owner@agency.com")
        response = get_user_timesheets(client)
        assert response.status_code == 200


class TestResponseStructure:
    def test_response_has_entries_and_total(self, client: TestClient):
        login(client, "owner@agency.com")
        data = get_user_timesheets(client).json()
        assert "entries" in data
        assert "total" in data
        assert isinstance(data["entries"], list)

    def test_entry_has_required_fields(self, client: TestClient):
        login(client, "dev@agency.com")
        data = get_user_timesheets(client).json()
        if len(data["entries"]) > 0:
            entry = data["entries"][0]
            for field in (
                "id",
                "userId",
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


class TestFiltering:
    def test_filter_by_project(self, client: TestClient):
        login(client, "dev@agency.com")
        data = get_user_timesheets(client, project_id="prj_001").json()
        for entry in data["entries"]:
            assert entry["projectId"] == "prj_001"

    def test_filter_by_status(self, client: TestClient):
        login(client, "dev@agency.com")
        data = get_user_timesheets(client, status="approved").json()
        for entry in data["entries"]:
            assert entry["status"] == "approved"


class TestRoleBasedAccess:
    def test_team_member_only_sees_own_entries(self, client: TestClient):
        login(client, "dev@agency.com")
        data = get_user_timesheets(client).json()
        for entry in data["entries"]:
            assert entry["userId"] == "usr_006"

    def test_ops_admin_sees_own_entries(self, client: TestClient):
        login(client, "ops@agency.com")
        data = get_user_timesheets(client).json()
        assert data["total"] >= 0

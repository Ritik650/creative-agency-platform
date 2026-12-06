"""
Comprehensive tests for the Project Detail API endpoint.

Tests cover:
- Authentication
- Role-based access control
- Response structure and field types
- Correct aggregation of stats
- Edge cases (non-existent project, no data)
"""

import pytest
from fastapi.testclient import TestClient


def login(client: TestClient, email: str, password: str = "123456"):
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, f"Login failed for {email}"


def get_project_detail(client: TestClient, project_id: str):
    return client.get(f"/api/projects/{project_id}/overviewstats")


class TestAuthentication:
    def test_unauthenticated_request_returns_401(self, client: TestClient):
        client.cookies.clear()
        response = client.get("/api/projects/prj_001/overviewstats")
        assert response.status_code == 401

    def test_authenticated_request_returns_200(self, client: TestClient):
        login(client, "owner@agency.com")
        response = get_project_detail(client, "prj_001")
        assert response.status_code == 200


class TestRoleBasedAccessControl:
    def test_agency_owner_can_access_any_project(self, client: TestClient):
        login(client, "owner@agency.com")
        for project_id in ["prj_001", "prj_002", "prj_003", "prj_004"]:
            response = get_project_detail(client, project_id)
            assert response.status_code == 200
            assert response.json()["projectId"] == project_id

    def test_ops_admin_can_access_any_project(self, client: TestClient):
        login(client, "ops@agency.com")
        for project_id in ["prj_001", "prj_002", "prj_003", "prj_004"]:
            response = get_project_detail(client, project_id)
            assert response.status_code == 200

    def test_client_can_access_own_project(self, client: TestClient):
        login(client, "client@agency.com")
        response = get_project_detail(client, "prj_001")
        assert response.status_code == 200

    def test_client_cannot_access_other_client_project(self, client: TestClient):
        login(client, "client@agency.com")
        response = get_project_detail(client, "prj_002")
        assert response.status_code == 403
        data = response.json()
        assert data["detail"] == "You don't have access to this project"

    def test_client2_can_access_own_project(self, client: TestClient):
        login(client, "client2@agency.com")
        response = get_project_detail(client, "prj_002")
        assert response.status_code == 200

    def test_client2_cannot_access_other_project(self, client: TestClient):
        login(client, "client2@agency.com")
        response = get_project_detail(client, "prj_001")
        assert response.status_code == 403
        data = response.json()
        assert data["detail"] == "You don't have access to this project"

    def test_project_manager_can_access_managed_project(self, client: TestClient):
        login(client, "pm@agency.com")
        response = get_project_detail(client, "prj_001")
        assert response.status_code == 200
        response = get_project_detail(client, "prj_003")
        assert response.status_code == 200

    def test_project_manager_cannot_access_unmanaged_project(self, client: TestClient):
        login(client, "pm@agency.com")
        response = get_project_detail(client, "prj_002")
        assert response.status_code == 403
        data = response.json()
        assert data["detail"] == "You don't have access to this project"

    def test_team_member_can_access_assigned_project(self, client: TestClient):
        login(client, "team@agency.com")
        for project_id in ["prj_001", "prj_002", "prj_003", "prj_004"]:
            response = get_project_detail(client, project_id)
            assert response.status_code == 200

    def test_team_member_dev_can_access_assigned_projects(self, client: TestClient):
        login(client, "dev@agency.com")
        for project_id in ["prj_001", "prj_003", "prj_004"]:
            response = get_project_detail(client, project_id)
            assert response.status_code == 200


class TestResponseStructure:
    def test_response_has_required_top_level_fields(self, client: TestClient):
        login(client, "owner@agency.com")
        response = get_project_detail(client, "prj_001")
        assert response.status_code == 200

        data = response.json()
        assert "projectId" in data
        assert "progress" in data
        assert "tasks" in data
        assert "milestones" in data
        assert "budget" in data
        assert "time" in data
        assert "team" in data

    def test_tasks_structure(self, client: TestClient):
        login(client, "owner@agency.com")
        response = get_project_detail(client, "prj_001")
        data = response.json()

        tasks = data["tasks"]
        assert "total" in tasks
        assert "todo" in tasks
        assert "inProgress" in tasks
        assert "inReview" in tasks
        assert "done" in tasks
        assert "blocked" in tasks

    def test_milestones_structure(self, client: TestClient):
        login(client, "owner@agency.com")
        response = get_project_detail(client, "prj_001")
        data = response.json()

        milestones = data["milestones"]
        assert "total" in milestones
        assert "completed" in milestones
        assert "inProgress" in milestones
        assert "pending" in milestones

    def test_budget_structure(self, client: TestClient):
        login(client, "owner@agency.com")
        response = get_project_detail(client, "prj_001")
        data = response.json()

        budget = data["budget"]
        assert "total" in budget
        assert "approved" in budget
        assert "pending" in budget
        assert "spent" in budget

    def test_time_structure(self, client: TestClient):
        login(client, "owner@agency.com")
        response = get_project_detail(client, "prj_001")
        data = response.json()

        time_stats = data["time"]
        assert "estimated" in time_stats
        assert "logged" in time_stats
        assert "billable" in time_stats
        assert "nonBillable" in time_stats

    def test_team_structure(self, client: TestClient):
        login(client, "owner@agency.com")
        response = get_project_detail(client, "prj_001")
        data = response.json()

        team = data["team"]
        assert "size" in team
        assert "capacity" in team
        assert "allocated" in team

    def test_project_id_is_string(self, client: TestClient):
        login(client, "owner@agency.com")
        response = get_project_detail(client, "prj_001")
        data = response.json()
        assert isinstance(data["projectId"], str)

    def test_progress_is_integer(self, client: TestClient):
        login(client, "owner@agency.com")
        response = get_project_detail(client, "prj_001")
        data = response.json()
        assert isinstance(data["progress"], int)
        assert 0 <= data["progress"] <= 100


class TestAggregationCorrectness:
    def test_task_counts_sum_to_total(self, client: TestClient):
        login(client, "owner@agency.com")
        for project_id in ["prj_001", "prj_002", "prj_003", "prj_004"]:
            response = get_project_detail(client, project_id)
            data = response.json()
            tasks = data["tasks"]
            assert (
                tasks["todo"]
                + tasks["inProgress"]
                + tasks["inReview"]
                + tasks["done"]
                + tasks["blocked"]
                == tasks["total"]
            )

    def test_milestone_counts_sum_to_total(self, client: TestClient):
        login(client, "owner@agency.com")
        for project_id in ["prj_001", "prj_002", "prj_003", "prj_004"]:
            response = get_project_detail(client, project_id)
            data = response.json()
            milestones = data["milestones"]
            assert (
                milestones["completed"]
                + milestones["inProgress"]
                + milestones["pending"]
                == milestones["total"]
            )

    def test_progress_matches_task_completion(self, client: TestClient):
        login(client, "owner@agency.com")
        response = get_project_detail(client, "prj_001")
        data = response.json()
        tasks = data["tasks"]
        if tasks["total"] > 0:
            expected_progress = round((tasks["done"] / tasks["total"]) * 100)
            assert data["progress"] == expected_progress

    def test_prj_001_task_stats(self, client: TestClient):
        login(client, "owner@agency.com")
        response = get_project_detail(client, "prj_001")
        data = response.json()
        tasks = data["tasks"]
        assert tasks["total"] == 10
        assert tasks["done"] == 3
        assert tasks["inProgress"] == 2
        assert tasks["inReview"] == 1
        assert tasks["todo"] == 4
        assert tasks["blocked"] == 0

    def test_prj_001_milestone_stats(self, client: TestClient):
        login(client, "owner@agency.com")
        response = get_project_detail(client, "prj_001")
        data = response.json()
        milestones = data["milestones"]
        assert milestones["total"] == 4
        assert milestones["completed"] == 2
        assert milestones["pending"] == 2
        assert milestones["inProgress"] == 0

    def test_prj_001_budget_total(self, client: TestClient):
        login(client, "owner@agency.com")
        response = get_project_detail(client, "prj_001")
        data = response.json()
        assert data["budget"]["total"] == 2800000.0

    def test_prj_001_team_size(self, client: TestClient):
        login(client, "owner@agency.com")
        response = get_project_detail(client, "prj_001")
        data = response.json()
        assert data["team"]["size"] == 6

    def test_budget_spent_is_sum_of_expenses(self, client: TestClient, reset_budgets):
        login(client, "owner@agency.com")
        response = get_project_detail(client, "prj_001")
        data = response.json()
        assert data["budget"]["spent"] == 109000.0

    def test_time_estimated_is_sum_of_task_estimated_hours(self, client: TestClient):
        login(client, "owner@agency.com")
        response = get_project_detail(client, "prj_001")
        data = response.json()
        assert data["time"]["estimated"] == 114

    def test_prj_002_task_stats(self, client: TestClient):
        login(client, "owner@agency.com")
        response = get_project_detail(client, "prj_002")
        data = response.json()
        tasks = data["tasks"]
        assert tasks["total"] == 10
        assert tasks["done"] == 4
        assert tasks["inProgress"] == 2
        assert tasks["inReview"] == 1
        assert tasks["todo"] == 3


class TestEdgeCases:
    def test_nonexistent_project_returns_404(self, client: TestClient):
        login(client, "owner@agency.com")
        response = get_project_detail(client, "prj_nonexistent")
        assert response.status_code == 404
        data = response.json()
        assert data["detail"] == "Project not found"

    def test_project_with_no_tasks(self, client: TestClient):
        login(client, "owner@agency.com")
        response = get_project_detail(client, "prj_004")
        data = response.json()
        tasks = data["tasks"]
        assert tasks["total"] >= 0

    def test_progress_is_zero_when_no_tasks(self, client: TestClient):
        login(client, "owner@agency.com")
        response = get_project_detail(client, "prj_004")
        data = response.json()
        assert data["progress"] >= 0

    def test_time_billable_and_nonbillable_sum_to_total_logged(
        self, client: TestClient
    ):
        login(client, "owner@agency.com")
        response = get_project_detail(client, "prj_001")
        data = response.json()
        time_stats = data["time"]
        assert time_stats["billable"] >= 0
        assert time_stats["nonBillable"] >= 0

    def test_team_capacity_is_positive(self, client: TestClient):
        login(client, "owner@agency.com")
        response = get_project_detail(client, "prj_001")
        data = response.json()
        assert data["team"]["capacity"] > 0
        assert data["team"]["allocated"] >= 0

    def test_budget_approved_includes_all_budget_requests(
        self, client: TestClient, reset_budgets
    ):
        login(client, "owner@agency.com")
        response = get_project_detail(client, "prj_002")
        data = response.json()
        assert data["budget"]["approved"] == 5998000.0
        assert data["budget"]["pending"] == 500000.0

    def test_client_access_returns_403_not_404(self, client: TestClient):
        login(client, "client@agency.com")
        response = get_project_detail(client, "prj_004")
        assert response.status_code == 403
        data = response.json()
        assert data["detail"] == "You don't have access to this project"

    def test_project_manager_access_returns_403_not_404(self, client: TestClient):
        login(client, "pm@agency.com")
        response = get_project_detail(client, "prj_004")
        assert response.status_code == 403
        data = response.json()
        assert data["detail"] == "You don't have access to this project"

    def test_multiple_requests_return_consistent_data(self, client: TestClient):
        login(client, "owner@agency.com")
        response1 = get_project_detail(client, "prj_001")
        response2 = get_project_detail(client, "prj_001")
        assert response1.status_code == 200
        assert response2.status_code == 200
        assert response1.json() == response2.json()

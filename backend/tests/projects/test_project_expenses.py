"""
Tests for GET /api/projects/{projectId}/expenses.

Tests cover:
- Authentication (401)
- 404 for missing project
- Role-based access control (all 5 roles)
- Optional query filters: status, category
- Response structure: expenses array + stats object
- Stats are always project-wide (not filtered)
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


# =========================
# Helpers
# =========================


def login(email: str, password: str = "123456"):
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, f"Login failed for {email}"


def get_project_expenses(project_id: str, **params):
    return client.get(f"/api/projects/{project_id}/expenses", params=params)


# =====================================================
# AUTHENTICATION
# =====================================================


class TestAuthentication:
    def test_unauthenticated_returns_401(self):
        client.cookies.clear()
        response = get_project_expenses("prj_001")
        assert response.status_code == 401

    def test_authenticated_owner_returns_200(self):
        login("owner@agency.com")
        response = get_project_expenses("prj_001")
        assert response.status_code == 200
        client.cookies.clear()


# =====================================================
# 404
# =====================================================


class TestNotFound:
    def test_nonexistent_project_returns_404(self):
        login("owner@agency.com")
        response = get_project_expenses("prj_nonexistent")
        assert response.status_code == 404
        assert response.json()["detail"] == "Project not found"
        client.cookies.clear()


# =====================================================
# ROLE-BASED ACCESS CONTROL
# =====================================================


class TestRoleBasedAccessControl:
    def test_agency_owner_can_access_any_project(self):
        login("owner@agency.com")
        assert get_project_expenses("prj_001").status_code == 200
        assert get_project_expenses("prj_002").status_code == 200
        client.cookies.clear()

    def test_ops_admin_can_access_any_project(self):
        login("ops@agency.com")
        assert get_project_expenses("prj_001").status_code == 200
        client.cookies.clear()

    def test_project_manager_can_access_managed_project(self):
        """pm@agency.com manages prj_001."""
        login("pm@agency.com")
        assert get_project_expenses("prj_001").status_code == 200
        client.cookies.clear()

    def test_project_manager_cannot_access_unmanaged_project(self):
        """pm@agency.com does NOT manage prj_002."""
        login("pm@agency.com")
        response = get_project_expenses("prj_002")
        assert response.status_code == 403
        assert "access" in response.json()["detail"].lower()
        client.cookies.clear()

    def test_team_member_can_access_own_project(self):
        """copy@agency.com (usr_007) is a member of prj_001."""
        login("copy@agency.com")
        assert get_project_expenses("prj_001").status_code == 200
        client.cookies.clear()

    def test_team_member_cannot_access_other_project(self):
        """copy@agency.com (usr_007) is NOT a member of prj_003."""
        login("copy@agency.com")
        response = get_project_expenses("prj_003")
        assert response.status_code == 403
        client.cookies.clear()

    def test_client_can_access_own_project(self):
        """client@agency.com (usr_009) is the client for prj_001."""
        login("client@agency.com")
        assert get_project_expenses("prj_001").status_code == 200
        client.cookies.clear()

    def test_client_cannot_access_other_project(self):
        """client@agency.com (usr_009) is NOT the client for prj_002."""
        login("client@agency.com")
        response = get_project_expenses("prj_002")
        assert response.status_code == 403
        client.cookies.clear()


# =====================================================
# RESPONSE STRUCTURE
# =====================================================


class TestResponseStructure:
    def test_response_has_expenses_and_stats(self):
        """Response must contain 'expenses' list and 'stats' object."""
        login("owner@agency.com")
        data = get_project_expenses("prj_001").json()
        assert "expenses" in data
        assert "stats" in data
        assert isinstance(data["expenses"], list)
        client.cookies.clear()

    def test_stats_has_all_required_fields(self):
        """stats must include totalVerified, totalSubmitted, totalDisputed, totalAll, count."""
        login("owner@agency.com")
        stats = get_project_expenses("prj_001").json()["stats"]
        for field in (
            "totalVerified",
            "totalSubmitted",
            "totalDisputed",
            "totalAll",
            "count",
        ):
            assert field in stats, f"Missing stats field: {field}"
        client.cookies.clear()

    def test_stats_counts_are_non_negative(self):
        login("owner@agency.com")
        stats = get_project_expenses("prj_001").json()["stats"]
        for field in ("totalVerified", "totalSubmitted", "totalDisputed", "totalAll"):
            assert isinstance(stats[field], (int, float))
            assert stats[field] >= 0
        assert isinstance(stats["count"], int)
        assert stats["count"] >= 0
        client.cookies.clear()

    def test_stats_total_equals_sum_of_statuses(self):
        """totalAll must equal totalVerified + totalSubmitted + totalDisputed."""
        login("owner@agency.com")
        stats = get_project_expenses("prj_001").json()["stats"]
        computed = (
            stats["totalVerified"] + stats["totalSubmitted"] + stats["totalDisputed"]
        )
        assert abs(stats["totalAll"] - computed) < 0.01
        client.cookies.clear()

    def test_expense_item_has_required_fields(self):
        """Each expense object must include the expected fields."""
        login("owner@agency.com")
        expenses = get_project_expenses("prj_001").json()["expenses"]
        assert len(expenses) > 0, "prj_001 should have expenses in seed data"
        expense = expenses[0]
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
        ):
            assert field in expense, f"Missing expense field: {field}"
        client.cookies.clear()

    def test_all_expenses_belong_to_requested_project(self):
        """Every expense in the response must have projectId matching the path param."""
        login("owner@agency.com")
        expenses = get_project_expenses("prj_001").json()["expenses"]
        for expense in expenses:
            assert expense["projectId"] == "prj_001"
        client.cookies.clear()

    def test_no_server_error_on_valid_request(self):
        login("owner@agency.com")
        assert get_project_expenses("prj_001").status_code < 500
        client.cookies.clear()


# =====================================================
# QUERY FILTERS
# =====================================================


class TestQueryFilters:
    def test_filter_by_status_returns_only_matching_expenses(self):
        login("owner@agency.com")
        expenses = get_project_expenses("prj_001", status="verified").json()["expenses"]
        for expense in expenses:
            assert expense["status"] == "verified"
        client.cookies.clear()

    def test_filter_by_status_submitted(self):
        login("owner@agency.com")
        expenses = get_project_expenses("prj_001", status="submitted").json()[
            "expenses"
        ]
        for expense in expenses:
            assert expense["status"] == "submitted"
        client.cookies.clear()

    def test_filter_by_category_returns_only_matching_expenses(self):
        login("owner@agency.com")
        expenses = get_project_expenses("prj_001", category="software").json()[
            "expenses"
        ]
        for expense in expenses:
            assert expense["category"] == "software"
        client.cookies.clear()

    def test_combined_filters(self):
        """Combining status + category must respect both."""
        login("owner@agency.com")
        expenses = get_project_expenses(
            "prj_001", status="verified", category="software"
        ).json()["expenses"]
        for expense in expenses:
            assert expense["status"] == "verified"
            assert expense["category"] == "software"
        client.cookies.clear()

    def test_stats_are_project_wide_regardless_of_filters(self):
        """Stats must count all project expenses, not just filtered ones."""
        login("owner@agency.com")
        all_data = get_project_expenses("prj_001").json()
        filtered_data = get_project_expenses("prj_001", status="verified").json()
        assert all_data["stats"]["totalAll"] == filtered_data["stats"]["totalAll"]
        assert all_data["stats"]["count"] == filtered_data["stats"]["count"]
        client.cookies.clear()

    def test_nonexistent_status_returns_empty_expenses(self):
        login("owner@agency.com")
        expenses = get_project_expenses("prj_001", status="nonexistent_status").json()[
            "expenses"
        ]
        assert expenses == []
        client.cookies.clear()

    def test_nonexistent_category_returns_empty_expenses(self):
        login("owner@agency.com")
        expenses = get_project_expenses(
            "prj_001", category="nonexistent_category"
        ).json()["expenses"]
        assert expenses == []
        client.cookies.clear()

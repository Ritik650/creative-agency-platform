"""
Tests for GET /api/projects/{projectId}/timesheets.

Tests cover:
- Authentication (401)
- 404 for missing project
- Role-based access control (all 5 roles)
- Response structure: entries array + summary object
- Summary aggregation correctness (billable, nonBillable, total)
- Entry item field validation
- Seed data verification for specific projects
- All entries belong to requested project
"""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


# =========================
# Helpers
# =========================


def login(email: str, password: str = "123456"):
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, f"Login failed for {email}"


def get_project_timesheets(project_id: str):
    return client.get(f"/api/projects/{project_id}/timesheets")


# =====================================================
# AUTHENTICATION
# =====================================================


class TestAuthentication:
    def test_unauthenticated_returns_401(self):
        client.cookies.clear()
        response = get_project_timesheets("prj_001")
        assert response.status_code == 401

    def test_authenticated_owner_returns_200(self):
        login("owner@agency.com")
        response = get_project_timesheets("prj_001")
        assert response.status_code == 200
        client.cookies.clear()


# =====================================================
# 404
# =====================================================


class TestNotFound:
    def test_nonexistent_project_returns_404(self):
        login("owner@agency.com")
        response = get_project_timesheets("prj_nonexistent")
        assert response.status_code == 404
        assert response.json()["detail"] == "Project not found"
        client.cookies.clear()


# =====================================================
# ROLE-BASED ACCESS CONTROL
# =====================================================


class TestRoleBasedAccessControl:
    def test_agency_owner_can_access_any_project(self):
        login("owner@agency.com")
        assert get_project_timesheets("prj_001").status_code == 200
        assert get_project_timesheets("prj_002").status_code == 200
        assert get_project_timesheets("prj_003").status_code == 200
        assert get_project_timesheets("prj_004").status_code == 200
        client.cookies.clear()

    def test_ops_admin_can_access_any_project(self):
        login("ops@agency.com")
        assert get_project_timesheets("prj_001").status_code == 200
        assert get_project_timesheets("prj_004").status_code == 200
        client.cookies.clear()

    def test_project_manager_can_access_managed_project(self):
        """pm@agency.com (usr_003) manages prj_001 and prj_003."""
        login("pm@agency.com")
        assert get_project_timesheets("prj_001").status_code == 200
        assert get_project_timesheets("prj_003").status_code == 200
        client.cookies.clear()

    def test_project_manager_cannot_access_unmanaged_project(self):
        """pm@agency.com does NOT manage prj_002 or prj_004."""
        login("pm@agency.com")
        response = get_project_timesheets("prj_002")
        assert response.status_code == 403
        assert "access" in response.json()["detail"].lower()
        client.cookies.clear()

    def test_project_manager2_can_access_own_projects(self):
        """pm2@agency.com (usr_004) manages prj_002 and prj_004."""
        login("pm2@agency.com")
        assert get_project_timesheets("prj_002").status_code == 200
        assert get_project_timesheets("prj_004").status_code == 200
        client.cookies.clear()

    def test_project_manager2_cannot_access_other_projects(self):
        login("pm2@agency.com")
        response = get_project_timesheets("prj_001")
        assert response.status_code == 403
        client.cookies.clear()

    def test_team_member_can_access_own_project(self):
        """copy@agency.com (usr_007) is a member of prj_001."""
        login("copy@agency.com")
        assert get_project_timesheets("prj_001").status_code == 200
        client.cookies.clear()

    def test_team_member_cannot_access_other_project(self):
        """copy@agency.com (usr_007) is NOT a member of prj_003."""
        login("copy@agency.com")
        response = get_project_timesheets("prj_003")
        assert response.status_code == 403
        client.cookies.clear()

    def test_client_can_access_own_project(self):
        """client@agency.com (usr_009) -> cli_001 -> prj_001."""
        login("client@agency.com")
        response = get_project_timesheets("prj_001")
        assert response.status_code == 200
        client.cookies.clear()

    def test_client_cannot_access_other_project(self):
        """client@agency.com is NOT linked to prj_002."""
        login("client@agency.com")
        response = get_project_timesheets("prj_002")
        assert response.status_code == 403
        client.cookies.clear()


# =====================================================
# RESPONSE STRUCTURE
# =====================================================


class TestResponseStructure:
    def test_response_has_entries_and_summary(self):
        login("owner@agency.com")
        data = get_project_timesheets("prj_001").json()
        assert "entries" in data
        assert "summary" in data
        assert isinstance(data["entries"], list)
        client.cookies.clear()

    def test_summary_has_all_required_fields(self):
        """summary must include billable, nonBillable, total."""
        login("owner@agency.com")
        summary = get_project_timesheets("prj_001").json()["summary"]
        for field in ("billable", "nonBillable", "total"):
            assert field in summary, f"Missing summary field: {field}"
        client.cookies.clear()

    def test_summary_values_are_non_negative_numbers(self):
        login("owner@agency.com")
        summary = get_project_timesheets("prj_001").json()["summary"]
        for field in ("billable", "nonBillable", "total"):
            assert isinstance(summary[field], (int, float))
            assert summary[field] >= 0
        client.cookies.clear()

    def test_summary_total_equals_billable_plus_nonbillable(self):
        """total must equal billable + nonBillable."""
        login("owner@agency.com")
        summary = get_project_timesheets("prj_001").json()["summary"]
        computed = summary["billable"] + summary["nonBillable"]
        assert abs(summary["total"] - computed) < 0.01
        client.cookies.clear()

    def test_entry_item_has_required_fields(self):
        """Each entry must include all expected fields."""
        login("owner@agency.com")
        entries = get_project_timesheets("prj_001").json()["entries"]
        assert len(entries) > 0, "prj_001 should have entries in seed data"
        entry = entries[0]
        for field in (
            "id",
            "userId",
            "userName",
            "taskId",
            "taskTitle",
            "projectId",
            "date",
            "hours",
            "description",
            "billable",
            "status",
        ):
            assert field in entry, f"Missing entry field: {field}"
        client.cookies.clear()

    def test_all_entries_belong_to_requested_project(self):
        login("owner@agency.com")
        entries = get_project_timesheets("prj_001").json()["entries"]
        for entry in entries:
            assert entry["projectId"] == "prj_001"
        client.cookies.clear()

    def test_entry_hours_is_positive_number(self):
        login("owner@agency.com")
        entries = get_project_timesheets("prj_001").json()["entries"]
        for entry in entries:
            assert isinstance(entry["hours"], (int, float))
            assert entry["hours"] > 0
        client.cookies.clear()

    def test_entry_status_is_valid_value(self):
        """Status must be one of: draft, submitted, approved, rejected."""
        login("owner@agency.com")
        entries = get_project_timesheets("prj_001").json()["entries"]
        valid_statuses = {"draft", "submitted", "approved", "rejected"}
        for entry in entries:
            assert entry["status"] in valid_statuses
        client.cookies.clear()

    def test_entry_billable_is_boolean(self):
        login("owner@agency.com")
        entries = get_project_timesheets("prj_001").json()["entries"]
        for entry in entries:
            assert isinstance(entry["billable"], bool)
        client.cookies.clear()

    def test_entry_has_user_name_not_empty(self):
        login("owner@agency.com")
        entries = get_project_timesheets("prj_001").json()["entries"]
        for entry in entries:
            assert entry["userName"]
            assert entry["userName"] != "Unknown"
        client.cookies.clear()

    def test_entry_has_task_title_not_empty(self):
        login("owner@agency.com")
        entries = get_project_timesheets("prj_001").json()["entries"]
        for entry in entries:
            assert entry["taskTitle"]
            assert entry["taskTitle"] != "Unknown"
        client.cookies.clear()

    def test_no_server_error_on_valid_request(self):
        login("owner@agency.com")
        assert get_project_timesheets("prj_001").status_code < 500
        client.cookies.clear()


# =====================================================
# SEED DATA VERIFICATION
# =====================================================


class TestSeedData:
    def test_prj_001_has_16_entries(self):
        """prj_001 has tse_001-011, tse_024, tse_026, tse_027, tse_029, tse_031."""
        login("owner@agency.com")
        entries = get_project_timesheets("prj_001").json()["entries"]
        assert len(entries) == 16
        client.cookies.clear()

    def test_prj_001_summary_billable(self):
        """prj_001 billable: 4+6+4+5+5+8+6+4+8+7+5+4+6+10 = 82.0."""
        login("owner@agency.com")
        summary = get_project_timesheets("prj_001").json()["summary"]
        assert summary["billable"] == 82.0
        client.cookies.clear()

    def test_prj_001_summary_non_billable(self):
        """prj_001 non-billable: 2.0 (tse_024) + 3.0 (tse_029) = 5.0."""
        login("owner@agency.com")
        summary = get_project_timesheets("prj_001").json()["summary"]
        assert summary["nonBillable"] == 5.0
        client.cookies.clear()

    def test_prj_001_summary_total(self):
        """prj_001 total: 82.0 + 5.0 = 87.0."""
        login("owner@agency.com")
        summary = get_project_timesheets("prj_001").json()["summary"]
        assert summary["total"] == 87.0
        client.cookies.clear()

    def test_prj_001_has_approved_entries(self):
        login("owner@agency.com")
        entries = get_project_timesheets("prj_001").json()["entries"]
        approved = [e for e in entries if e["status"] == "approved"]
        assert len(approved) == 9
        client.cookies.clear()

    def test_prj_001_has_submitted_entries(self):
        login("owner@agency.com")
        entries = get_project_timesheets("prj_001").json()["entries"]
        submitted = [e for e in entries if e["status"] == "submitted"]
        assert len(submitted) == 6
        client.cookies.clear()

    def test_prj_001_has_rejected_entry(self):
        """tse_031 is rejected."""
        login("owner@agency.com")
        entries = get_project_timesheets("prj_001").json()["entries"]
        rejected = [e for e in entries if e["status"] == "rejected"]
        assert len(rejected) == 1
        assert rejected[0]["id"] == "tse_031"
        client.cookies.clear()

    def test_prj_001_rejected_entry_has_reason(self):
        login("owner@agency.com")
        entries = get_project_timesheets("prj_001").json()["entries"]
        rejected = [e for e in entries if e["status"] == "rejected"]
        assert rejected[0]["rejectedReason"] is not None
        client.cookies.clear()

    def test_prj_002_has_11_entries(self):
        """prj_002 has tse_012-019, tse_025, tse_028, tse_030."""
        login("owner@agency.com")
        entries = get_project_timesheets("prj_002").json()["entries"]
        assert len(entries) == 11
        client.cookies.clear()

    def test_prj_002_summary(self):
        """prj_002: billable=6+6+8+7+8+8+8+8+5=64, nonBillable=1.5+4=5.5, total=69.5."""
        login("owner@agency.com")
        summary = get_project_timesheets("prj_002").json()["summary"]
        assert summary["billable"] == 64.0
        assert summary["nonBillable"] == 5.5
        assert summary["total"] == 69.5
        client.cookies.clear()

    def test_prj_003_has_4_entries(self):
        """prj_003 has tse_020-023."""
        login("owner@agency.com")
        entries = get_project_timesheets("prj_003").json()["entries"]
        assert len(entries) == 4
        client.cookies.clear()

    def test_prj_003_summary(self):
        """prj_003: billable=8+6+4=18, nonBillable=6, total=24."""
        login("owner@agency.com")
        summary = get_project_timesheets("prj_003").json()["summary"]
        assert summary["billable"] == 18.0
        assert summary["nonBillable"] == 6.0
        assert summary["total"] == 24.0
        client.cookies.clear()

    def test_prj_004_has_no_entries(self):
        """prj_004 has no timesheet entries."""
        login("owner@agency.com")
        data = get_project_timesheets("prj_004").json()
        assert len(data["entries"]) == 0
        assert data["summary"]["billable"] == 0
        assert data["summary"]["nonBillable"] == 0
        assert data["summary"]["total"] == 0
        client.cookies.clear()

    def test_prj_001_entries_sorted_by_date_desc(self):
        """Entries should be returned in descending date order."""
        login("owner@agency.com")
        entries = get_project_timesheets("prj_001").json()["entries"]
        dates = [e["date"] for e in entries]
        assert dates == sorted(dates, reverse=True)
        client.cookies.clear()

    def test_prj_001_contains_expected_entry_ids(self):
        """Verify specific entry IDs are present."""
        login("owner@agency.com")
        entries = get_project_timesheets("prj_001").json()["entries"]
        entry_ids = {e["id"] for e in entries}
        expected = {
            "tse_001",
            "tse_002",
            "tse_003",
            "tse_004",
            "tse_005",
            "tse_006",
            "tse_007",
            "tse_008",
            "tse_009",
            "tse_010",
            "tse_011",
            "tse_024",
            "tse_026",
            "tse_027",
            "tse_029",
            "tse_031",
        }
        assert entry_ids == expected
        client.cookies.clear()

    def test_prj_001_tse_031_has_correct_details(self):
        """tse_031: usr_005, tsk_003, 10.0h, billable, rejected."""
        login("owner@agency.com")
        entries = get_project_timesheets("prj_001").json()["entries"]
        tse_031 = next(e for e in entries if e["id"] == "tse_031")
        assert tse_031["userId"] == "usr_005"
        assert tse_031["taskId"] == "tsk_003"
        assert tse_031["hours"] == 10.0
        assert tse_031["billable"] is True
        assert tse_031["status"] == "rejected"
        client.cookies.clear()

    def test_prj_001_tse_024_is_non_billable(self):
        """tse_024: usr_003, internal review, non-billable."""
        login("owner@agency.com")
        entries = get_project_timesheets("prj_001").json()["entries"]
        tse_024 = next(e for e in entries if e["id"] == "tse_024")
        assert tse_024["billable"] is False
        assert tse_024["hours"] == 2.0
        assert tse_024["status"] == "approved"
        client.cookies.clear()

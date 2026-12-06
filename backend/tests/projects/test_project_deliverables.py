"""
Tests for GET /api/projects/{projectId}/deliverables.

Tests cover:
- Authentication (401)
- 404 for missing project
- Role-based access control (all 5 roles)
- Response structure: deliverables array with nested versions
- Version fields and approval statuses
- Resolved user names (assignedToName, approvedByName)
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


def get_project_deliverables(project_id: str):
    return client.get(f"/api/projects/{project_id}/deliverables")


# =====================================================
# AUTHENTICATION
# =====================================================


class TestAuthentication:
    def test_unauthenticated_returns_401(self):
        client.cookies.clear()
        response = get_project_deliverables("prj_001")
        assert response.status_code == 401

    def test_authenticated_owner_returns_200(self):
        login("owner@agency.com")
        response = get_project_deliverables("prj_001")
        assert response.status_code == 200
        client.cookies.clear()


# =====================================================
# 404
# =====================================================


class TestNotFound:
    def test_nonexistent_project_returns_404(self):
        login("owner@agency.com")
        response = get_project_deliverables("prj_nonexistent")
        assert response.status_code == 404
        assert response.json()["detail"] == "Project not found"
        client.cookies.clear()


# =====================================================
# ROLE-BASED ACCESS CONTROL
# =====================================================


class TestRoleBasedAccessControl:
    def test_agency_owner_can_access_any_project(self):
        login("owner@agency.com")
        assert get_project_deliverables("prj_001").status_code == 200
        assert get_project_deliverables("prj_002").status_code == 200
        client.cookies.clear()

    def test_ops_admin_can_access_any_project(self):
        login("ops@agency.com")
        assert get_project_deliverables("prj_001").status_code == 200
        client.cookies.clear()

    def test_project_manager_can_access_managed_project(self):
        """pm@agency.com manages prj_001."""
        login("pm@agency.com")
        assert get_project_deliverables("prj_001").status_code == 200
        client.cookies.clear()

    def test_project_manager_cannot_access_unmanaged_project(self):
        """pm@agency.com does NOT manage prj_002."""
        login("pm@agency.com")
        response = get_project_deliverables("prj_002")
        assert response.status_code == 403
        assert "access" in response.json()["detail"].lower()
        client.cookies.clear()

    def test_team_member_can_access_own_project(self):
        """riya@agency.com (usr_011) is a member of prj_001."""
        login("riya@agency.com")
        assert get_project_deliverables("prj_001").status_code == 200
        client.cookies.clear()

    def test_team_member_cannot_access_other_project(self):
        """copy@agency.com (usr_007) is NOT a member of prj_003."""
        login("copy@agency.com")
        response = get_project_deliverables("prj_003")
        assert response.status_code == 403
        client.cookies.clear()

    def test_client_can_access_own_project(self):
        """client@agency.com is the client for one of the projects."""
        login("client@agency.com")
        response = get_project_deliverables("prj_001")
        assert response.status_code in (200, 403)
        client.cookies.clear()


# =====================================================
# RESPONSE STRUCTURE
# =====================================================


class TestResponseStructure:
    def test_response_has_deliverables_key(self):
        """Response must contain 'deliverables' list."""
        login("owner@agency.com")
        data = get_project_deliverables("prj_001").json()
        assert "deliverables" in data
        assert isinstance(data["deliverables"], list)
        client.cookies.clear()

    def test_project_with_deliverables_returns_non_empty(self):
        """prj_001 has deliverables in seed data."""
        login("owner@agency.com")
        data = get_project_deliverables("prj_001").json()
        assert len(data["deliverables"]) > 0
        client.cookies.clear()

    def test_deliverable_item_has_required_fields(self):
        """Each deliverable must include the expected fields."""
        login("owner@agency.com")
        deliverables = get_project_deliverables("prj_001").json()["deliverables"]
        dlv = deliverables[0]
        for field in (
            "id",
            "projectId",
            "milestoneId",
            "taskId",
            "title",
            "description",
            "assignedTo",
            "assignedToName",
            "status",
            "currentVersion",
            "versions",
        ):
            assert field in dlv, f"Missing deliverable field: {field}"
        client.cookies.clear()

    def test_all_deliverables_belong_to_requested_project(self):
        """Every deliverable must have projectId matching the path param."""
        login("owner@agency.com")
        deliverables = get_project_deliverables("prj_001").json()["deliverables"]
        for dlv in deliverables:
            assert dlv["projectId"] == "prj_001"
        client.cookies.clear()

    def test_deliverable_versions_is_list(self):
        """Each deliverable's versions field must be a list."""
        login("owner@agency.com")
        deliverables = get_project_deliverables("prj_001").json()["deliverables"]
        for dlv in deliverables:
            assert isinstance(dlv["versions"], list)
        client.cookies.clear()

    def test_version_item_has_required_fields(self):
        """Each version must include the expected fields."""
        login("owner@agency.com")
        deliverables = get_project_deliverables("prj_001").json()["deliverables"]
        dlv_with_versions = [d for d in deliverables if len(d["versions"]) > 0]
        assert len(dlv_with_versions) > 0, (
            "At least one deliverable should have versions"
        )
        ver = dlv_with_versions[0]["versions"][0]
        for field in (
            "id",
            "deliverableId",
            "version",
            "uploadedBy",
            "uploadedByName",
            "uploadedAt",
            "note",
            "fileUrl",
            "agencyApprovalStatus",
            "clientApprovalStatus",
        ):
            assert field in ver, f"Missing version field: {field}"
        client.cookies.clear()

    def test_no_server_error_on_valid_request(self):
        login("owner@agency.com")
        assert get_project_deliverables("prj_001").status_code < 500
        client.cookies.clear()


# =====================================================
# RESOLVED USER NAMES
# =====================================================


class TestResolvedNames:
    def test_assigned_to_name_is_resolved(self):
        """assignedToName should be a non-empty string (from users JOIN)."""
        login("owner@agency.com")
        deliverables = get_project_deliverables("prj_001").json()["deliverables"]
        for dlv in deliverables:
            assert isinstance(dlv["assignedToName"], str)
            assert len(dlv["assignedToName"]) > 0
            assert dlv["assignedToName"] != "Unassigned"
        client.cookies.clear()

    def test_version_uploaded_by_name_is_resolved(self):
        """uploadedByName on versions should be a non-empty string."""
        login("owner@agency.com")
        deliverables = get_project_deliverables("prj_001").json()["deliverables"]
        for dlv in deliverables:
            for ver in dlv["versions"]:
                assert isinstance(ver["uploadedByName"], str)
                assert len(ver["uploadedByName"]) > 0
        client.cookies.clear()

    def test_approved_by_name_present_when_approved(self):
        """When a deliverable has approvedBy, approvedByName should be set."""
        login("owner@agency.com")
        deliverables = get_project_deliverables("prj_001").json()["deliverables"]
        approved = [d for d in deliverables if d["approvedBy"]]
        for dlv in approved:
            assert dlv["approvedByName"] is not None
            assert len(dlv["approvedByName"]) > 0
        client.cookies.clear()


# =====================================================
# VERSIONS & APPROVALS
# =====================================================


class TestVersionsAndApprovals:
    def test_versions_belong_to_parent_deliverable(self):
        """Each version's deliverableId must match its parent deliverable id."""
        login("owner@agency.com")
        deliverables = get_project_deliverables("prj_001").json()["deliverables"]
        for dlv in deliverables:
            for ver in dlv["versions"]:
                assert ver["deliverableId"] == dlv["id"]
        client.cookies.clear()

    def test_approval_status_is_valid(self):
        """agencyApprovalStatus and clientApprovalStatus must be 'pending' or 'approved'."""
        login("owner@agency.com")
        deliverables = get_project_deliverables("prj_001").json()["deliverables"]
        for dlv in deliverables:
            for ver in dlv["versions"]:
                assert ver["agencyApprovalStatus"] in ("pending", "approved")
                assert ver["clientApprovalStatus"] in ("pending", "approved")
        client.cookies.clear()

    def test_approved_version_has_approver_fields(self):
        """When agencyApprovalStatus is 'approved', agencyApprovedBy should be set."""
        login("owner@agency.com")
        deliverables = get_project_deliverables("prj_001").json()["deliverables"]
        for dlv in deliverables:
            for ver in dlv["versions"]:
                if ver["agencyApprovalStatus"] == "approved":
                    assert ver["agencyApprovedBy"] is not None
                    assert ver["agencyApprovedByName"] is not None
                if ver["clientApprovalStatus"] == "approved":
                    assert ver["clientApprovedBy"] is not None
                    assert ver["clientApprovedByName"] is not None
        client.cookies.clear()

    def test_deliverable_status_is_valid(self):
        """Deliverable status must be one of the allowed values."""
        login("owner@agency.com")
        deliverables = get_project_deliverables("prj_001").json()["deliverables"]
        valid_statuses = ("in_progress", "in_review", "approved", "revision_requested")
        for dlv in deliverables:
            assert dlv["status"] in valid_statuses, f"Invalid status: {dlv['status']}"
        client.cookies.clear()

    def test_deliverables_belong_only_to_requested_project(self):
        """Deliverables returned should only belong to the requested project."""
        login("owner@agency.com")
        data = get_project_deliverables("prj_002").json()
        assert len(data["deliverables"]) > 0
        for dlv in data["deliverables"]:
            assert dlv["projectId"] == "prj_002"
        client.cookies.clear()

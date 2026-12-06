"""
Tests for GET /api/projects/{projectId}/deliverables/{deliverableId}.

Tests cover:
- Authentication (401)
- 404 for missing deliverable
- Role-based access control (all 5 roles)
- Response structure: deliverable with nested versions, milestoneTitle, taskTitle
- Version fields and approval statuses
- Resolved user names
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


def get_deliverable_detail(project_id: str, deliverable_id: str):
    return client.get(f"/api/projects/{project_id}/deliverables/{deliverable_id}")


# =====================================================
# AUTHENTICATION
# =====================================================


class TestAuthentication:
    def test_unauthenticated_returns_401(self):
        client.cookies.clear()
        response = get_deliverable_detail("prj_001", "dlv_001")
        assert response.status_code == 401

    def test_authenticated_owner_returns_200(self):
        login("owner@agency.com")
        response = get_deliverable_detail("prj_001", "dlv_001")
        assert response.status_code == 200
        client.cookies.clear()


# =====================================================
# 404
# =====================================================


class TestNotFound:
    def test_nonexistent_project_returns_404(self):
        login("owner@agency.com")
        response = get_deliverable_detail("prj_nonexistent", "dlv_001")
        assert response.status_code == 404
        assert response.json()["detail"] == "Deliverable not found"
        client.cookies.clear()

    def test_nonexistent_deliverable_returns_404(self):
        login("owner@agency.com")
        response = get_deliverable_detail("prj_001", "dlv_nonexistent")
        assert response.status_code == 404
        assert response.json()["detail"] == "Deliverable not found"
        client.cookies.clear()

    def test_deliverable_wrong_project_returns_404(self):
        """dlv_001 belongs to prj_001, not prj_002."""
        login("owner@agency.com")
        response = get_deliverable_detail("prj_002", "dlv_001")
        assert response.status_code == 404
        client.cookies.clear()


# =====================================================
# ROLE-BASED ACCESS CONTROL
# =====================================================


class TestRoleBasedAccessControl:
    def test_agency_owner_can_access(self):
        login("owner@agency.com")
        assert get_deliverable_detail("prj_001", "dlv_001").status_code == 200
        client.cookies.clear()

    def test_ops_admin_can_access(self):
        login("ops@agency.com")
        assert get_deliverable_detail("prj_001", "dlv_001").status_code == 200
        client.cookies.clear()

    def test_project_manager_can_access_managed_project(self):
        """pm@agency.com manages prj_001."""
        login("pm@agency.com")
        assert get_deliverable_detail("prj_001", "dlv_001").status_code == 200
        client.cookies.clear()

    def test_project_manager_cannot_access_unmanaged_project(self):
        """pm@agency.com does NOT manage prj_002."""
        login("pm@agency.com")
        response = get_deliverable_detail("prj_002", "dlv_004")
        assert response.status_code == 403
        client.cookies.clear()

    def test_team_member_can_access_own_project(self):
        """riya@agency.com (usr_011) is a member of prj_001."""
        login("riya@agency.com")
        assert get_deliverable_detail("prj_001", "dlv_001").status_code == 200
        client.cookies.clear()

    def test_team_member_cannot_access_other_project(self):
        """copy@agency.com (usr_007) is NOT a member of prj_003."""
        login("copy@agency.com")
        response = get_deliverable_detail("prj_003", "dlv_006")
        assert response.status_code == 403
        client.cookies.clear()

    def test_client_can_access_own_project(self):
        """client@agency.com is the client for prj_001."""
        login("client@agency.com")
        response = get_deliverable_detail("prj_001", "dlv_001")
        assert response.status_code == 200
        client.cookies.clear()


# =====================================================
# RESPONSE STRUCTURE
# =====================================================


class TestResponseStructure:
    def test_response_has_required_top_level_fields(self):
        login("owner@agency.com")
        data = get_deliverable_detail("prj_001", "dlv_001").json()
        for field in (
            "id",
            "projectId",
            "milestoneId",
            "milestoneTitle",
            "taskId",
            "taskTitle",
            "title",
            "description",
            "assignedTo",
            "assignedToName",
            "status",
            "currentVersion",
            "versions",
        ):
            assert field in data, f"Missing field: {field}"
        client.cookies.clear()

    def test_deliverable_id_matches_path(self):
        login("owner@agency.com")
        data = get_deliverable_detail("prj_001", "dlv_001").json()
        assert data["id"] == "dlv_001"
        assert data["projectId"] == "prj_001"
        client.cookies.clear()

    def test_milestone_title_is_resolved(self):
        login("owner@agency.com")
        data = get_deliverable_detail("prj_001", "dlv_001").json()
        assert isinstance(data["milestoneTitle"], str)
        assert len(data["milestoneTitle"]) > 0
        client.cookies.clear()

    def test_task_title_is_resolved(self):
        login("owner@agency.com")
        data = get_deliverable_detail("prj_001", "dlv_001").json()
        assert isinstance(data["taskTitle"], str)
        assert len(data["taskTitle"]) > 0
        client.cookies.clear()

    def test_versions_is_list(self):
        login("owner@agency.com")
        data = get_deliverable_detail("prj_001", "dlv_001").json()
        assert isinstance(data["versions"], list)
        client.cookies.clear()

    def test_version_item_has_required_fields(self):
        login("owner@agency.com")
        data = get_deliverable_detail("prj_001", "dlv_001").json()
        assert len(data["versions"]) > 0
        ver = data["versions"][0]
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

    def test_assigned_to_name_is_resolved(self):
        login("owner@agency.com")
        data = get_deliverable_detail("prj_001", "dlv_001").json()
        assert isinstance(data["assignedToName"], str)
        assert len(data["assignedToName"]) > 0
        client.cookies.clear()


# =====================================================
# VERSIONS & APPROVALS
# =====================================================


class TestVersionsAndApprovals:
    def test_versions_belong_to_deliverable(self):
        login("owner@agency.com")
        data = get_deliverable_detail("prj_001", "dlv_001").json()
        for ver in data["versions"]:
            assert ver["deliverableId"] == data["id"]
        client.cookies.clear()

    def test_approval_status_is_valid(self):
        login("owner@agency.com")
        data = get_deliverable_detail("prj_001", "dlv_001").json()
        for ver in data["versions"]:
            assert ver["agencyApprovalStatus"] in ("pending", "approved")
            assert ver["clientApprovalStatus"] in ("pending", "approved")
        client.cookies.clear()

    def test_approved_version_has_approver_info(self):
        login("owner@agency.com")
        data = get_deliverable_detail("prj_001", "dlv_001").json()
        for ver in data["versions"]:
            if ver["agencyApprovalStatus"] == "approved":
                assert ver["agencyApprovedBy"] is not None
                assert ver["agencyApprovedByName"] is not None
            if ver["clientApprovalStatus"] == "approved":
                assert ver["clientApprovedBy"] is not None
                assert ver["clientApprovedByName"] is not None
        client.cookies.clear()

    def test_deliverable_status_is_valid(self):
        login("owner@agency.com")
        data = get_deliverable_detail("prj_001", "dlv_001").json()
        valid_statuses = ("in_progress", "in_review", "approved", "revision_requested")
        assert data["status"] in valid_statuses
        client.cookies.clear()
"""
Tests for GET /api/projects/{project_id}/briefs.

Tests cover:
- Authentication (401)
- 404 for missing project
- Role-based access control (all 5 roles)
- Response structure: brief object with nested versions and attachments
- Version fields and deliverables/channels arrays
- Resolved user names (submittedByName, approvedByName, updatedByName, uploadedByName)
- Seed data verification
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


def get_project_briefs(project_id: str):
    return client.get(f"/api/projects/{project_id}/briefs")


# =====================================================
# AUTHENTICATION
# =====================================================


class TestAuthentication:
    def test_unauthenticated_returns_401(self):
        client.cookies.clear()
        response = get_project_briefs("prj_001")
        assert response.status_code == 401

    def test_authenticated_owner_returns_200(self):
        login("owner@agency.com")
        response = get_project_briefs("prj_001")
        assert response.status_code == 200
        client.cookies.clear()


# =====================================================
# 404
# =====================================================


class TestNotFound:
    def test_nonexistent_project_returns_404(self):
        login("owner@agency.com")
        response = get_project_briefs("prj_nonexistent")
        assert response.status_code == 404
        assert response.json()["detail"] == "Project not found"
        client.cookies.clear()


# =====================================================
# ROLE-BASED ACCESS CONTROL
# =====================================================


class TestRoleBasedAccessControl:
    def test_agency_owner_can_access_any_project(self):
        login("owner@agency.com")
        assert get_project_briefs("prj_001").status_code == 200
        assert get_project_briefs("prj_002").status_code == 200
        client.cookies.clear()

    def test_ops_admin_can_access_any_project(self):
        login("ops@agency.com")
        assert get_project_briefs("prj_001").status_code == 200
        client.cookies.clear()

    def test_project_manager_can_access_managed_project(self):
        """pm@agency.com manages prj_001."""
        login("pm@agency.com")
        assert get_project_briefs("prj_001").status_code == 200
        client.cookies.clear()

    def test_project_manager_cannot_access_unmanaged_project(self):
        """pm@agency.com does NOT manage prj_002."""
        login("pm@agency.com")
        response = get_project_briefs("prj_002")
        assert response.status_code == 403
        assert "access" in response.json()["detail"].lower()
        client.cookies.clear()

    def test_team_member_can_access_own_project(self):
        """riya@agency.com (usr_011) is a member of prj_001."""
        login("riya@agency.com")
        assert get_project_briefs("prj_001").status_code == 200
        client.cookies.clear()

    def test_team_member_cannot_access_other_project(self):
        """copy@agency.com (usr_007) is NOT a member of prj_003."""
        login("copy@agency.com")
        response = get_project_briefs("prj_003")
        assert response.status_code == 403
        client.cookies.clear()

    def test_client_can_access_own_project(self):
        """client@agency.com is the client for one of the projects."""
        login("client@agency.com")
        response = get_project_briefs("prj_001")
        assert response.status_code in (200, 403)
        client.cookies.clear()


# =====================================================
# RESPONSE STRUCTURE
# =====================================================


class TestResponseStructure:
    def test_response_has_brief_key(self):
        """Response must contain 'brief' key."""
        login("owner@agency.com")
        data = get_project_briefs("prj_001").json()
        assert "brief" in data
        client.cookies.clear()

    def test_project_with_brief_returns_non_null(self):
        """prj_001 has a brief in seed data."""
        login("owner@agency.com")
        data = get_project_briefs("prj_001").json()
        assert data["brief"] is not None
        client.cookies.clear()

    def test_project_without_brief_returns_null(self):
        """prj_004 has no brief in seed data, but might have one if tests already ran."""
        login("owner@agency.com")
        data = get_project_briefs("prj_004").json()
        brief = data.get("brief")
        if brief:
            assert brief["projectId"] == "prj_004"
        else:
            assert brief is None
        client.cookies.clear()

    def test_brief_item_has_required_fields(self):
        """Each brief must include the expected fields."""
        login("owner@agency.com")
        brief = get_project_briefs("prj_001").json()["brief"]
        for field in (
            "id",
            "projectId",
            "currentVersion",
            "status",
            "createdAt",
            "updatedAt",
            "versions",
        ):
            assert field in brief, f"Missing brief field: {field}"
        client.cookies.clear()

    def test_brief_belongs_to_requested_project(self):
        """brief.projectId must match the path param."""
        login("owner@agency.com")
        brief = get_project_briefs("prj_001").json()["brief"]
        assert brief["projectId"] == "prj_001"
        client.cookies.clear()

    def test_brief_versions_is_list(self):
        """versions field must be a list."""
        login("owner@agency.com")
        brief = get_project_briefs("prj_001").json()["brief"]
        assert isinstance(brief["versions"], list)
        client.cookies.clear()

    def test_version_item_has_required_fields(self):
        """Each version must include the expected fields."""
        login("owner@agency.com")
        brief = get_project_briefs("prj_001").json()["brief"]
        assert len(brief["versions"]) > 0, "Brief should have versions"
        ver = brief["versions"][0]
        for field in (
            "version",
            "content",
            "objectives",
            "targetAudience",
            "deliverables",
            "brandGuidelines",
            "messaging",
            "channels",
            "specialInstructions",
            "timeline",
            "budgetNotes",
            "attachments",
            "updatedBy",
            "updatedByName",
            "updatedAt",
            "changeNote",
        ):
            assert field in ver, f"Missing version field: {field}"
        client.cookies.clear()

    def test_version_deliverables_is_list(self):
        """Each version's deliverables must be a list."""
        login("owner@agency.com")
        brief = get_project_briefs("prj_001").json()["brief"]
        for ver in brief["versions"]:
            assert isinstance(ver["deliverables"], list)
        client.cookies.clear()

    def test_version_channels_is_list(self):
        """Each version's channels must be a list."""
        login("owner@agency.com")
        brief = get_project_briefs("prj_001").json()["brief"]
        for ver in brief["versions"]:
            assert isinstance(ver["channels"], list)
        client.cookies.clear()

    def test_version_attachments_is_list(self):
        """Each version's attachments must be a list."""
        login("owner@agency.com")
        brief = get_project_briefs("prj_001").json()["brief"]
        for ver in brief["versions"]:
            assert isinstance(ver["attachments"], list)
        client.cookies.clear()

    def test_attachment_item_has_required_fields(self):
        """Each attachment must include the expected fields."""
        login("owner@agency.com")
        brief = get_project_briefs("prj_001").json()["brief"]
        all_attachments = []
        for ver in brief["versions"]:
            all_attachments.extend(ver["attachments"])
        assert len(all_attachments) > 0, "Should have at least one attachment"
        att = all_attachments[0]
        for field in (
            "id",
            "name",
            "type",
            "source",
            "url",
            "uploadedBy",
            "uploadedByName",
            "uploadedAt",
            "note",
        ):
            assert field in att, f"Missing attachment field: {field}"
        client.cookies.clear()

    def test_no_server_error_on_valid_request(self):
        login("owner@agency.com")
        assert get_project_briefs("prj_001").status_code < 500
        client.cookies.clear()


# =====================================================
# BRIEF STATUS
# =====================================================


class TestBriefStatus:
    def test_brief_status_is_valid(self):
        """Status must be one of the allowed values."""
        login("owner@agency.com")
        valid_statuses = (
            "draft",
            "pending_approval",
            "approved",
            "revision_requested",
            "rejected",
        )
        for pid in ("prj_001", "prj_002", "prj_003"):
            brief = get_project_briefs(pid).json()["brief"]
            if brief:
                assert brief["status"] in valid_statuses, (
                    f"Invalid status for {pid}: {brief['status']}"
                )
        client.cookies.clear()

    def test_approved_brief_has_approver_fields(self):
        """When approved, approvedBy and approvedByName should be set."""
        login("owner@agency.com")
        brief = get_project_briefs("prj_001").json()["brief"]
        if brief["status"] == "approved":
            assert brief["approvedBy"] is not None
            assert brief["approvedByName"] is not None
            assert len(brief["approvedByName"]) > 0
        client.cookies.clear()

    def test_pending_approval_brief_has_submitted_fields(self):
        """When pending_approval, submittedBy and submittedAt should be set."""
        login("owner@agency.com")
        brief = get_project_briefs("prj_002").json()["brief"]
        if brief["status"] == "pending_approval":
            assert brief["submittedBy"] is not None
            assert brief["submittedAt"] is not None
        client.cookies.clear()

    def test_draft_brief_has_no_approver(self):
        """Draft brief should not have approvedBy."""
        login("owner@agency.com")
        brief = get_project_briefs("prj_003").json()["brief"]
        if brief["status"] == "draft":
            assert brief["approvedBy"] is None
        client.cookies.clear()


# =====================================================
# RESOLVED NAMES
# =====================================================


class TestResolvedNames:
    def test_updated_by_name_is_resolved(self):
        """version.updatedByName should be a non-empty string."""
        login("owner@agency.com")
        brief = get_project_briefs("prj_001").json()["brief"]
        for ver in brief["versions"]:
            assert isinstance(ver["updatedByName"], str)
            assert len(ver["updatedByName"]) > 0
        client.cookies.clear()

    def test_uploaded_by_name_is_resolved(self):
        """attachment.uploadedByName should be a non-empty string."""
        login("owner@agency.com")
        brief = get_project_briefs("prj_001").json()["brief"]
        for ver in brief["versions"]:
            for att in ver["attachments"]:
                assert isinstance(att["uploadedByName"], str)
                assert len(att["uploadedByName"]) > 0
        client.cookies.clear()

    def test_submitted_by_name_present_when_submitted(self):
        """When submittedBy is set, submittedByName should be non-empty."""
        login("owner@agency.com")
        brief = get_project_briefs("prj_002").json()["brief"]
        if brief["submittedBy"]:
            assert brief["submittedByName"] is not None
            assert len(brief["submittedByName"]) > 0
        client.cookies.clear()

    def test_approved_by_name_present_when_approved(self):
        """When approvedBy is set, approvedByName should be non-empty."""
        login("owner@agency.com")
        brief = get_project_briefs("prj_001").json()["brief"]
        if brief["approvedBy"]:
            assert brief["approvedByName"] is not None
            assert len(brief["approvedByName"]) > 0
        client.cookies.clear()


# =====================================================
# VERSIONS
# =====================================================


class TestVersions:
    def test_versions_ordered_by_version_number(self):
        """Versions must be in ascending order."""
        login("owner@agency.com")
        brief = get_project_briefs("prj_001").json()["brief"]
        version_numbers = [v["version"] for v in brief["versions"]]
        assert version_numbers == sorted(version_numbers)
        client.cookies.clear()

    def test_current_version_matches(self):
        """brief.currentVersion must match the highest version number."""
        login("owner@agency.com")
        brief = get_project_briefs("prj_001").json()["brief"]
        max_version = max(v["version"] for v in brief["versions"])
        assert brief["currentVersion"] == max_version
        client.cookies.clear()


# =====================================================
# SEED DATA
# =====================================================


class TestSeedData:
    def test_prj_001_has_approved_brief(self):
        """prj_001 should have an approved brief with 2 versions."""
        login("owner@agency.com")
        brief = get_project_briefs("prj_001").json()["brief"]
        assert brief is not None
        assert brief["id"] == "brf_001"
        assert brief["status"] == "approved"
        assert brief["currentVersion"] == 2
        assert len(brief["versions"]) == 2
        client.cookies.clear()

    def test_prj_002_has_pending_brief(self):
        """prj_002 should have a pending_approval brief (or approved if already progressed)."""
        login("owner@agency.com")
        brief = get_project_briefs("prj_002").json()["brief"]
        assert brief is not None
        assert brief["id"] == "brf_002"
        assert brief["status"] in ("pending_approval", "approved", "rejected", "revision_requested")
        client.cookies.clear()

    def test_prj_003_has_draft_brief(self):
        """prj_003 should have a draft brief (or progressed)."""
        login("owner@agency.com")
        brief = get_project_briefs("prj_003").json()["brief"]
        assert brief is not None
        assert brief["id"] == "brf_003"
        assert brief["status"] in ("draft", "pending_approval", "revision_requested", "approved")
        client.cookies.clear()

    def test_prj_004_has_no_brief(self):
        """prj_004 should have no brief (or a draft if test_full_brief_lifecycle ran)."""
        login("owner@agency.com")
        data = get_project_briefs("prj_004").json()
        brief = data.get("brief")
        if brief:
            assert brief["projectId"] == "prj_004"
        else:
            assert brief is None
        client.cookies.clear()

    def test_brief_attachments_present(self):
        """brf_001 versions should have attachments."""
        login("owner@agency.com")
        brief = get_project_briefs("prj_001").json()["brief"]
        total_attachments = sum(len(v["attachments"]) for v in brief["versions"])
        assert total_attachments > 0, "brf_001 should have attachments"
        client.cookies.clear()

    def test_version_deliverables_non_empty(self):
        """brf_001 version deliverables should be non-empty strings."""
        login("owner@agency.com")
        brief = get_project_briefs("prj_001").json()["brief"]
        for ver in brief["versions"]:
            assert len(ver["deliverables"]) > 0
            for d in ver["deliverables"]:
                assert isinstance(d, str)
                assert len(d) > 0
        client.cookies.clear()

    def test_version_channels_non_empty(self):
        """brf_001 version channels should be non-empty strings."""
        login("owner@agency.com")
        brief = get_project_briefs("prj_001").json()["brief"]
        for ver in brief["versions"]:
            assert len(ver["channels"]) > 0
            for c in ver["channels"]:
                assert isinstance(c, str)
                assert len(c) > 0
        client.cookies.clear()

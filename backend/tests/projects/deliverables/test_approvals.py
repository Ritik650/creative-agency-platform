"""
Tests for approval endpoints:
- POST .../approve-agency
- POST .../approve-client

Tests cover:
- Authentication (401)
- RBAC (agency_owner/project_manager for agency, client for client)
- 404 for missing deliverable/version
- 409 for already approved
- Successful approval
- Dual approval triggers current_version update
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


def approve_agency(project_id: str, deliverable_id: str, version: str):
    return client.post(
        f"/api/projects/{project_id}/deliverables/{deliverable_id}/versions/{version}/approve-agency"
    )


def approve_client(project_id: str, deliverable_id: str, version: str):
    return client.post(
        f"/api/projects/{project_id}/deliverables/{deliverable_id}/versions/{version}/approve-client"
    )


# =====================================================
# AGENCY APPROVAL — AUTHENTICATION
# =====================================================


class TestAgencyApprovalAuthentication:
    def test_unauthenticated_returns_401(self):
        client.cookies.clear()
        response = approve_agency("prj_001", "dlv_003", "1.0")
        assert response.status_code == 401


# =====================================================
# AGENCY APPROVAL — RBAC
# =====================================================


class TestAgencyApprovalRBAC:
    def test_agency_owner_can_approve(self):
        """dlv_007 v1.0 has pending agency approval."""
        login("owner@agency.com")
        response = approve_agency("prj_003", "dlv_007", "1.0")
        assert response.status_code == 200
        client.cookies.clear()

    def test_project_manager_can_approve(self):
        """pm@agency.com manages prj_001. dlv_003 v1.0 has pending agency."""
        login("pm@agency.com")
        response = approve_agency("prj_001", "dlv_003", "1.0")
        assert response.status_code == 200
        client.cookies.clear()

    def test_team_member_cannot_approve(self):
        login("riya@agency.com")
        response = approve_agency("prj_004", "dlv_008", "1.0")
        assert response.status_code == 403
        client.cookies.clear()

    def test_client_cannot_approve_agency(self):
        login("client@agency.com")
        response = approve_agency("prj_004", "dlv_008", "1.0")
        assert response.status_code == 403
        client.cookies.clear()


# =====================================================
# AGENCY APPROVAL — 404
# =====================================================


class TestAgencyApprovalNotFound:
    def test_nonexistent_deliverable_returns_404(self):
        login("owner@agency.com")
        response = approve_agency("prj_001", "dlv_nonexistent", "1.0")
        assert response.status_code == 404
        client.cookies.clear()

    def test_nonexistent_version_returns_404(self):
        login("owner@agency.com")
        response = approve_agency("prj_001", "dlv_001", "99.0")
        assert response.status_code == 404
        client.cookies.clear()

    def test_deliverable_wrong_project_returns_404(self):
        login("owner@agency.com")
        response = approve_agency("prj_002", "dlv_001", "1.0")
        assert response.status_code == 404
        client.cookies.clear()


# =====================================================
# AGENCY APPROVAL — 409
# =====================================================


class TestAgencyApprovalConflict:
    def test_already_approved_returns_409(self):
        """dlv_001 v1.0 already has agency approved in seed data."""
        login("owner@agency.com")
        response = approve_agency("prj_001", "dlv_001", "1.0")
        assert response.status_code == 409
        assert "already approved" in response.json()["detail"].lower()
        client.cookies.clear()


# =====================================================
# AGENCY APPROVAL — SUCCESS
# =====================================================


class TestAgencyApprovalSuccess:
    def test_approval_returns_correct_fields(self):
        login("owner@agency.com")
        response = approve_agency("prj_004", "dlv_008", "1.0")
        assert response.status_code == 200
        data = response.json()
        for field in (
            "deliverableId",
            "version",
            "agencyApprovalStatus",
            "clientApprovalStatus",
            "currentVersion",
            "status",
        ):
            assert field in data, f"Missing field: {field}"
        client.cookies.clear()

    def test_agency_approval_status_set_to_approved(self):
        """Upload a new version first, then approve it to avoid conflicts."""
        login("owner@agency.com")
        # Upload new version
        client.post(
            "/api/projects/prj_001/deliverables/dlv_003/versions",
            json={"version": "85.0", "note": "For approval test", "fileUrl": "/files/test.fig"},
        )
        # Now approve it
        response = approve_agency("prj_001", "dlv_003", "85.0")
        assert response.status_code == 200
        assert response.json()["agencyApprovalStatus"] == "approved"
        client.cookies.clear()


# =====================================================
# CLIENT APPROVAL — AUTHENTICATION
# =====================================================


class TestClientApprovalAuthentication:
    def test_unauthenticated_returns_401(self):
        client.cookies.clear()
        response = approve_client("prj_001", "dlv_003", "1.0")
        assert response.status_code == 401


# =====================================================
# CLIENT APPROVAL — RBAC
# =====================================================


class TestClientApprovalRBAC:
    def test_client_can_approve(self):
        """client@agency.com is the client for prj_001. dlv_003 v1.0 has pending client."""
        login("client@agency.com")
        response = approve_client("prj_001", "dlv_003", "1.0")
        assert response.status_code == 200
        client.cookies.clear()

    def test_agency_owner_cannot_approve_client(self):
        login("owner@agency.com")
        response = approve_client("prj_004", "dlv_008", "1.0")
        assert response.status_code == 403
        client.cookies.clear()

    def test_project_manager_cannot_approve_client(self):
        login("pm@agency.com")
        response = approve_client("prj_004", "dlv_008", "1.0")
        assert response.status_code == 403
        client.cookies.clear()


# =====================================================
# CLIENT APPROVAL — 404
# =====================================================


class TestClientApprovalNotFound:
    def test_nonexistent_deliverable_returns_404(self):
        login("client@agency.com")
        response = approve_client("prj_001", "dlv_nonexistent", "1.0")
        assert response.status_code == 404
        client.cookies.clear()

    def test_nonexistent_version_returns_404(self):
        login("client@agency.com")
        response = approve_client("prj_001", "dlv_001", "99.0")
        assert response.status_code == 404
        client.cookies.clear()


# =====================================================
# CLIENT APPROVAL — 409
# =====================================================


class TestClientApprovalConflict:
    def test_already_approved_returns_409(self):
        """dlv_001 v1.0 already has client approved in seed data."""
        login("client@agency.com")
        response = approve_client("prj_001", "dlv_001", "1.0")
        assert response.status_code == 409
        client.cookies.clear()


# =====================================================
# CLIENT APPROVAL — SUCCESS
# =====================================================


class TestClientApprovalSuccess:
    def test_client_approval_status_set_to_approved(self):
        """client@agency.com is client for prj_001. dlv_002 v2.0 has pending client."""
        login("client@agency.com")
        response = approve_client("prj_001", "dlv_002", "2.0")
        assert response.status_code == 200
        assert response.json()["clientApprovalStatus"] == "approved"
        client.cookies.clear()


# =====================================================
# DUAL APPROVAL — CURRENT VERSION UPDATE
# =====================================================


class TestDualApproval:
    def test_dual_approval_updates_current_version(self):
        """
        dlv_005 v2.0 has both pending. Approve agency first, then client.
        After both, currentVersion should be '2.0' and status 'approved'.
        """
        # Agency approval
        login("owner@agency.com")
        resp1 = approve_agency("prj_002", "dlv_005", "2.0")
        assert resp1.status_code == 200
        data1 = resp1.json()
        assert data1["agencyApprovalStatus"] == "approved"
        # Client hasn't approved yet
        assert data1["clientApprovalStatus"] == "pending"
        client.cookies.clear()

        # Client approval
        login("client2@agency.com")
        resp2 = approve_client("prj_002", "dlv_005", "2.0")
        assert resp2.status_code == 200
        data2 = resp2.json()
        assert data2["currentVersion"] == "2.0"
        assert data2["status"] == "approved"
        client.cookies.clear()

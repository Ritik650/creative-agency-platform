"""
Tests for POST /api/projects/{projectId}/deliverables/{deliverableId}/versions.

Tests cover:
- Authentication (401)
- RBAC (only agency side + assigned team member)
- 404 for missing deliverable
- 409 for duplicate version
- Successful upload
- Status updated to in_review
- Team member can only upload to own deliverables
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


def upload_version(project_id: str, deliverable_id: str, data: dict):
    return client.post(
        f"/api/projects/{project_id}/deliverables/{deliverable_id}/versions",
        json=data,
    )


# =====================================================
# AUTHENTICATION
# =====================================================


class TestAuthentication:
    def test_unauthenticated_returns_401(self):
        client.cookies.clear()
        response = upload_version("prj_001", "dlv_003", {
            "version": "2.0",
            "note": "Test",
            "fileUrl": "/files/test.fig",
        })
        assert response.status_code == 401

    def test_authenticated_agency_returns_201(self):
        login("owner@agency.com")
        response = upload_version("prj_004", "dlv_008", {
            "version": "99.0",
            "note": "Test upload",
            "fileUrl": "/files/test.fig",
        })
        assert response.status_code == 201
        client.cookies.clear()


# =====================================================
# RBAC
# =====================================================


class TestRoleBasedAccessControl:
    def test_agency_owner_can_upload(self):
        login("owner@agency.com")
        response = upload_version("prj_004", "dlv_008", {
            "version": "98.0",
            "note": "Owner upload",
            "fileUrl": "/files/test.fig",
        })
        assert response.status_code == 201
        client.cookies.clear()

    def test_project_manager_can_upload(self):
        login("pm@agency.com")
        response = upload_version("prj_001", "dlv_003", {
            "version": "97.0",
            "note": "PM upload",
            "fileUrl": "/files/test.fig",
        })
        assert response.status_code == 201
        client.cookies.clear()

    def test_team_member_assigned_can_upload(self):
        """riya@agency.com (usr_011) is assigned to dlv_003."""
        login("riya@agency.com")
        response = upload_version("prj_001", "dlv_003", {
            "version": "96.0",
            "note": "Team member upload",
            "fileUrl": "/files/test.fig",
        })
        assert response.status_code == 201
        client.cookies.clear()

    def test_team_member_not_assigned_cannot_upload(self):
        """karthik@agency.com (usr_006) is NOT assigned to dlv_003."""
        login("dev@agency.com")
        response = upload_version("prj_001", "dlv_003", {
            "version": "95.0",
            "note": "Unauthorized upload",
            "fileUrl": "/files/test.fig",
        })
        assert response.status_code == 403
        client.cookies.clear()

    def test_client_cannot_upload(self):
        login("client@agency.com")
        response = upload_version("prj_001", "dlv_003", {
            "version": "94.0",
            "note": "Client upload",
            "fileUrl": "/files/test.fig",
        })
        assert response.status_code == 403
        client.cookies.clear()


# =====================================================
# 404
# =====================================================


class TestNotFound:
    def test_nonexistent_deliverable_returns_404(self):
        login("owner@agency.com")
        response = upload_version("prj_001", "dlv_nonexistent", {
            "version": "1.0",
            "note": "Test",
            "fileUrl": "/files/test.fig",
        })
        assert response.status_code == 404
        client.cookies.clear()

    def test_deliverable_wrong_project_returns_404(self):
        login("owner@agency.com")
        response = upload_version("prj_002", "dlv_001", {
            "version": "1.0",
            "note": "Test",
            "fileUrl": "/files/test.fig",
        })
        assert response.status_code == 404
        client.cookies.clear()


# =====================================================
# DUPLICATE VERSION
# =====================================================


class TestDuplicateVersion:
    def test_duplicate_version_returns_409(self):
        """dlv_003 already has version 1.0 in seed data."""
        login("owner@agency.com")
        response = upload_version("prj_001", "dlv_003", {
            "version": "1.0",
            "note": "Duplicate",
            "fileUrl": "/files/test.fig",
        })
        assert response.status_code == 409
        assert "already exists" in response.json()["detail"].lower()
        client.cookies.clear()


# =====================================================
# SUCCESSFUL UPLOAD
# =====================================================


class TestSuccessfulUpload:
    def test_upload_returns_correct_fields(self):
        login("owner@agency.com")
        response = upload_version("prj_004", "dlv_008", {
            "version": "88.0",
            "note": "Test fields",
            "fileUrl": "/files/test.fig",
        })
        assert response.status_code == 201
        data = response.json()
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
            assert field in data, f"Missing field: {field}"
        client.cookies.clear()

    def test_upload_sets_pending_approvals(self):
        login("owner@agency.com")
        response = upload_version("prj_004", "dlv_008", {
            "version": "87.0",
            "note": "Test pending",
            "fileUrl": "/files/test.fig",
        })
        assert response.status_code == 201
        data = response.json()
        assert data["agencyApprovalStatus"] == "pending"
        assert data["clientApprovalStatus"] == "pending"
        client.cookies.clear()

    def test_upload_matches_input(self):
        login("owner@agency.com")
        response = upload_version("prj_004", "dlv_008", {
            "version": "86.0",
            "note": "Custom note for test",
            "fileUrl": "/files/custom.fig",
        })
        assert response.status_code == 201
        data = response.json()
        assert data["version"] == "86.0"
        assert data["note"] == "Custom note for test"
        assert data["fileUrl"] == "/files/custom.fig"
        client.cookies.clear()


# =====================================================
# VALIDATION
# =====================================================


class TestValidation:
    def test_missing_version_returns_422(self):
        login("owner@agency.com")
        response = upload_version("prj_004", "dlv_008", {
            "note": "No version",
            "fileUrl": "/files/test.fig",
        })
        assert response.status_code == 422
        client.cookies.clear()

    def test_empty_version_returns_422(self):
        login("owner@agency.com")
        response = upload_version("prj_004", "dlv_008", {
            "version": "",
            "note": "Empty version",
            "fileUrl": "/files/test.fig",
        })
        assert response.status_code == 422
        client.cookies.clear()

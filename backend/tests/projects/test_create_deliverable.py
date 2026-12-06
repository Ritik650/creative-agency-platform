"""
Tests for POST /api/projects/{projectId}/deliverables.

Tests cover:
- Authentication (401)
- 404 for missing project
- 404 for task not in project
- 404 for milestone not in project
- Role-based access control (all 5 roles)
- Validation (missing fields, empty title)
- Success: 201 with correct response structure
- Verifies deliverable + initial version created in DB
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.main import app
from app.db.database import SessionLocal

client = TestClient(app)


# =========================
# Helpers
# =========================


def login(email: str, password: str = "123456"):
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, f"Login failed for {email}"


def create_deliverable(project_id: str, data: dict):
    return client.post(f"/api/projects/{project_id}/deliverables", json=data)


def delete_deliverable(deliverable_id: str):
    """Clean up a deliverable created during tests."""
    with SessionLocal() as session:
        session.execute(
            text("DELETE FROM deliverable_versions WHERE deliverable_id = :did"),
            {"did": deliverable_id},
        )
        session.execute(
            text("DELETE FROM deliverables WHERE id = :did"),
            {"did": deliverable_id},
        )
        session.commit()


VALID_PAYLOAD = {
    "title": "Test Deliverable",
    "description": "A test deliverable description",
    "milestoneId": "ms_002",
    "taskId": "tsk_003",
}


# =====================================================
# AUTHENTICATION
# =====================================================


class TestAuthentication:
    def test_unauthenticated_returns_401(self):
        client.cookies.clear()
        response = create_deliverable("prj_001", VALID_PAYLOAD)
        assert response.status_code == 401

    def test_authenticated_owner_returns_201(self):
        login("owner@agency.com")
        response = create_deliverable("prj_001", VALID_PAYLOAD)
        assert response.status_code == 201
        # Cleanup
        if response.status_code == 201:
            delete_deliverable(response.json()["id"])
        client.cookies.clear()


# =====================================================
# 404 — PROJECT NOT FOUND
# =====================================================


class TestProjectNotFound:
    def test_nonexistent_project_returns_404(self):
        login("owner@agency.com")
        response = create_deliverable("prj_nonexistent", VALID_PAYLOAD)
        assert response.status_code == 404
        assert response.json()["detail"] == "Project not found"
        client.cookies.clear()


# =====================================================
# 404 — TASK NOT IN PROJECT
# =====================================================


class TestTaskValidation:
    def test_task_not_in_project_returns_404(self):
        """tsk_028 belongs to prj_004, not prj_001."""
        login("owner@agency.com")
        payload = {**VALID_PAYLOAD, "taskId": "tsk_028"}
        response = create_deliverable("prj_001", payload)
        assert response.status_code == 404
        assert "Task not found" in response.json()["detail"]
        client.cookies.clear()

    def test_nonexistent_task_returns_404(self):
        login("owner@agency.com")
        payload = {**VALID_PAYLOAD, "taskId": "tsk_nonexistent"}
        response = create_deliverable("prj_001", payload)
        assert response.status_code == 404
        client.cookies.clear()


# =====================================================
# 404 — MILESTONE NOT IN PROJECT
# =====================================================


class TestMilestoneValidation:
    def test_milestone_not_in_project_returns_404(self):
        """ms_005 belongs to prj_002, not prj_001."""
        login("owner@agency.com")
        payload = {**VALID_PAYLOAD, "milestoneId": "ms_005"}
        response = create_deliverable("prj_001", payload)
        assert response.status_code == 404
        assert "Milestone not found" in response.json()["detail"]
        client.cookies.clear()

    def test_nonexistent_milestone_returns_404(self):
        login("owner@agency.com")
        payload = {**VALID_PAYLOAD, "milestoneId": "ms_nonexistent"}
        response = create_deliverable("prj_001", payload)
        assert response.status_code == 404
        client.cookies.clear()


# =====================================================
# ROLE-BASED ACCESS CONTROL
# =====================================================


class TestRoleBasedAccessControl:
    def test_agency_owner_can_create(self):
        login("owner@agency.com")
        response = create_deliverable("prj_001", VALID_PAYLOAD)
        assert response.status_code == 201
        delete_deliverable(response.json()["id"])
        client.cookies.clear()

    def test_ops_admin_can_create(self):
        login("ops@agency.com")
        response = create_deliverable("prj_001", VALID_PAYLOAD)
        assert response.status_code == 201
        delete_deliverable(response.json()["id"])
        client.cookies.clear()

    def test_project_manager_can_create_for_own_project(self):
        """pm@agency.com manages prj_001."""
        login("pm@agency.com")
        response = create_deliverable("prj_001", VALID_PAYLOAD)
        assert response.status_code == 201
        delete_deliverable(response.json()["id"])
        client.cookies.clear()

    def test_project_manager_cannot_create_for_other_project(self):
        """pm@agency.com does NOT manage prj_002."""
        login("pm@agency.com")
        # Use a task and milestone from prj_002
        payload = {
            "title": "Test Deliverable",
            "description": "Test",
            "milestoneId": "ms_005",
            "taskId": "tsk_011",
        }
        response = create_deliverable("prj_002", payload)
        assert response.status_code == 403
        client.cookies.clear()

    def test_team_member_cannot_create(self):
        """riya@agency.com (team_member) should get 403."""
        login("riya@agency.com")
        response = create_deliverable("prj_001", VALID_PAYLOAD)
        assert response.status_code == 403
        assert "permission" in response.json()["detail"].lower()
        client.cookies.clear()

    def test_client_cannot_create(self):
        """client@agency.com (client role) should get 403."""
        login("client@agency.com")
        response = create_deliverable("prj_001", VALID_PAYLOAD)
        assert response.status_code == 403
        client.cookies.clear()


# =====================================================
# VALIDATION
# =====================================================


class TestValidation:
    def test_missing_title_returns_422(self):
        login("owner@agency.com")
        payload = {**VALID_PAYLOAD}
        del payload["title"]
        response = create_deliverable("prj_001", payload)
        assert response.status_code == 422
        client.cookies.clear()

    def test_empty_title_returns_422(self):
        login("owner@agency.com")
        payload = {**VALID_PAYLOAD, "title": ""}
        response = create_deliverable("prj_001", payload)
        assert response.status_code == 422
        client.cookies.clear()

    def test_missing_task_id_returns_422(self):
        login("owner@agency.com")
        payload = {**VALID_PAYLOAD}
        del payload["taskId"]
        response = create_deliverable("prj_001", payload)
        assert response.status_code == 422
        client.cookies.clear()

    def test_missing_milestone_id_returns_422(self):
        login("owner@agency.com")
        payload = {**VALID_PAYLOAD}
        del payload["milestoneId"]
        response = create_deliverable("prj_001", payload)
        assert response.status_code == 422
        client.cookies.clear()


# =====================================================
# SUCCESS — RESPONSE STRUCTURE
# =====================================================


class TestSuccessResponse:
    def test_returns_201_status(self):
        login("owner@agency.com")
        response = create_deliverable("prj_001", VALID_PAYLOAD)
        assert response.status_code == 201
        delete_deliverable(response.json()["id"])
        client.cookies.clear()

    def test_response_has_required_fields(self):
        login("owner@agency.com")
        response = create_deliverable("prj_001", VALID_PAYLOAD)
        data = response.json()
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
        ):
            assert field in data, f"Missing field: {field}"
        delete_deliverable(data["id"])
        client.cookies.clear()

    def test_response_project_id_matches(self):
        login("owner@agency.com")
        response = create_deliverable("prj_001", VALID_PAYLOAD)
        assert response.json()["projectId"] == "prj_001"
        delete_deliverable(response.json()["id"])
        client.cookies.clear()

    def test_response_status_is_in_progress(self):
        login("owner@agency.com")
        response = create_deliverable("prj_001", VALID_PAYLOAD)
        assert response.json()["status"] == "in_progress"
        delete_deliverable(response.json()["id"])
        client.cookies.clear()

    def test_response_title_matches(self):
        login("owner@agency.com")
        response = create_deliverable("prj_001", VALID_PAYLOAD)
        assert response.json()["title"] == "Test Deliverable"
        delete_deliverable(response.json()["id"])
        client.cookies.clear()

    def test_assigned_to_derived_from_task(self):
        """tsk_003 is assigned to usr_011 (riya)."""
        login("owner@agency.com")
        response = create_deliverable("prj_001", VALID_PAYLOAD)
        data = response.json()
        assert data["assignedTo"] == "usr_011"
        assert data["assignedToName"] == "Riya Malhotra"
        delete_deliverable(data["id"])
        client.cookies.clear()

    def test_description_trimmed(self):
        login("owner@agency.com")
        payload = {**VALID_PAYLOAD, "description": "  spaces around  "}
        response = create_deliverable("prj_001", payload)
        assert response.json()["description"] == "spaces around"
        delete_deliverable(response.json()["id"])
        client.cookies.clear()


# =====================================================
# SUCCESS — DATABASE VERIFICATION
# =====================================================


class TestDatabaseVerification:
    def test_deliverable_created_in_db(self):
        login("owner@agency.com")
        response = create_deliverable("prj_001", VALID_PAYLOAD)
        deliverable_id = response.json()["id"]

        with SessionLocal() as session:
            row = session.execute(
                text("SELECT id, project_id, status FROM deliverables WHERE id = :did"),
                {"did": deliverable_id},
            ).fetchone()
            assert row is not None
            assert row[1] == "prj_001"
            assert row[2] == "in_progress"

        delete_deliverable(deliverable_id)
        client.cookies.clear()

    def test_initial_version_created_in_db(self):
        login("owner@agency.com")
        response = create_deliverable("prj_001", VALID_PAYLOAD)
        deliverable_id = response.json()["id"]

        with SessionLocal() as session:
            row = session.execute(
                text("""
                    SELECT version, note, agency_approval_status, client_approval_status
                    FROM deliverable_versions
                    WHERE deliverable_id = :did
                """),
                {"did": deliverable_id},
            ).fetchone()
            assert row is not None
            assert row[0] == "1.0"
            assert row[1] == "Initial submission"
            assert row[2] == "pending"
            assert row[3] == "pending"

        delete_deliverable(deliverable_id)
        client.cookies.clear()

    def test_version_uploaded_by_is_task_assignee(self):
        """tsk_003 is assigned to usr_011."""
        login("owner@agency.com")
        response = create_deliverable("prj_001", VALID_PAYLOAD)
        deliverable_id = response.json()["id"]

        with SessionLocal() as session:
            row = session.execute(
                text("SELECT uploaded_by FROM deliverable_versions WHERE deliverable_id = :did"),
                {"did": deliverable_id},
            ).fetchone()
            assert row[0] == "usr_011"

        delete_deliverable(deliverable_id)
        client.cookies.clear()

    def test_deliverable_fields_match_payload(self):
        login("owner@agency.com")
        response = create_deliverable("prj_001", VALID_PAYLOAD)
        data = response.json()
        deliverable_id = data["id"]

        with SessionLocal() as session:
            row = session.execute(
                text("""
                    SELECT milestone_id, task_id, title, description
                    FROM deliverables WHERE id = :did
                """),
                {"did": deliverable_id},
            ).fetchone()
            assert row[0] == "ms_002"
            assert row[1] == "tsk_003"
            assert row[2] == "Test Deliverable"
            assert row[3] == "A test deliverable description"

        delete_deliverable(deliverable_id)
        client.cookies.clear()


# =====================================================
# EDGE CASES
# =====================================================


class TestEdgeCases:
    def test_empty_description_allowed(self):
        login("owner@agency.com")
        payload = {**VALID_PAYLOAD, "description": ""}
        response = create_deliverable("prj_001", payload)
        assert response.status_code == 201
        assert response.json()["description"] == ""
        delete_deliverable(response.json()["id"])
        client.cookies.clear()

    def test_title_with_spaces_trimmed(self):
        login("owner@agency.com")
        payload = {**VALID_PAYLOAD, "title": "  Trimmed Title  "}
        response = create_deliverable("prj_001", payload)
        assert response.json()["title"] == "Trimmed Title"
        delete_deliverable(response.json()["id"])
        client.cookies.clear()

    def test_id_starts_with_dlv_prefix(self):
        login("owner@agency.com")
        response = create_deliverable("prj_001", VALID_PAYLOAD)
        assert response.json()["id"].startswith("dlv_")
        delete_deliverable(response.json()["id"])
        client.cookies.clear()
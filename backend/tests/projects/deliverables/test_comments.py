"""
Tests for comments endpoints:
- GET  .../versions/{version}/comments
- POST .../versions/{version}/comments

Tests cover:
- Authentication (401)
- RBAC (all roles with project access)
- 404 for missing deliverable/version
- GET returns empty list when no comments
- POST creates comment with correct fields
- POST with parentId creates threaded reply
- POST with invalid parentId returns 404
- Validation (empty content returns 422)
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


def get_comments(project_id: str, deliverable_id: str, version: str):
    return client.get(
        f"/api/projects/{project_id}/deliverables/{deliverable_id}/versions/{version}/comments"
    )


def add_comment(project_id: str, deliverable_id: str, version: str, data: dict):
    return client.post(
        f"/api/projects/{project_id}/deliverables/{deliverable_id}/versions/{version}/comments",
        json=data,
    )


# =====================================================
# GET COMMENTS — AUTHENTICATION
# =====================================================


class TestGetCommentsAuthentication:
    def test_unauthenticated_returns_401(self):
        client.cookies.clear()
        response = get_comments("prj_001", "dlv_001", "1.0")
        assert response.status_code == 401

    def test_authenticated_returns_200(self):
        login("owner@agency.com")
        response = get_comments("prj_001", "dlv_001", "1.0")
        assert response.status_code == 200
        client.cookies.clear()


# =====================================================
# GET COMMENTS — RBAC
# =====================================================


class TestGetCommentsRBAC:
    def test_agency_owner_can_access(self):
        login("owner@agency.com")
        assert get_comments("prj_001", "dlv_001", "1.0").status_code == 200
        client.cookies.clear()

    def test_project_manager_can_access(self):
        login("pm@agency.com")
        assert get_comments("prj_001", "dlv_001", "1.0").status_code == 200
        client.cookies.clear()

    def test_team_member_can_access(self):
        login("riya@agency.com")
        assert get_comments("prj_001", "dlv_001", "1.0").status_code == 200
        client.cookies.clear()

    def test_client_can_access(self):
        login("client@agency.com")
        assert get_comments("prj_001", "dlv_001", "1.0").status_code == 200
        client.cookies.clear()

    def test_non_member_cannot_access(self):
        """copy@agency.com is NOT a member of prj_003."""
        login("copy@agency.com")
        response = get_comments("prj_003", "dlv_006", "1.0")
        assert response.status_code == 403
        client.cookies.clear()


# =====================================================
# GET COMMENTS — 404
# =====================================================


class TestGetCommentsNotFound:
    def test_nonexistent_deliverable_returns_404(self):
        login("owner@agency.com")
        response = get_comments("prj_001", "dlv_nonexistent", "1.0")
        assert response.status_code == 404
        client.cookies.clear()

    def test_deliverable_wrong_project_returns_404(self):
        login("owner@agency.com")
        response = get_comments("prj_002", "dlv_001", "1.0")
        assert response.status_code == 404
        client.cookies.clear()


# =====================================================
# GET COMMENTS — RESPONSE STRUCTURE
# =====================================================


class TestGetCommentsResponse:
    def test_response_has_comments_key(self):
        login("owner@agency.com")
        data = get_comments("prj_001", "dlv_001", "1.0").json()
        assert "comments" in data
        assert isinstance(data["comments"], list)
        client.cookies.clear()

    def test_comment_item_has_required_fields(self):
        """Create a comment first, then verify fields."""
        login("owner@agency.com")
        add_comment("prj_001", "dlv_003", "1.0", {"content": "Test comment for fields"})
        data = get_comments("prj_001", "dlv_003", "1.0").json()
        if len(data["comments"]) > 0:
            cmt = data["comments"][-1]
            for field in (
                "id",
                "deliverableId",
                "deliverableVersion",
                "userId",
                "userName",
                "content",
                "createdAt",
            ):
                assert field in cmt, f"Missing field: {field}"
        client.cookies.clear()

    def test_comments_ordered_by_created_at(self):
        login("owner@agency.com")
        data = get_comments("prj_001", "dlv_001", "1.0").json()
        comments = data["comments"]
        if len(comments) > 1:
            for i in range(len(comments) - 1):
                assert comments[i]["createdAt"] <= comments[i + 1]["createdAt"]
        client.cookies.clear()


# =====================================================
# POST COMMENT — AUTHENTICATION
# =====================================================


class TestAddCommentAuthentication:
    def test_unauthenticated_returns_401(self):
        client.cookies.clear()
        response = add_comment("prj_001", "dlv_001", "1.0", {"content": "Test"})
        assert response.status_code == 401


# =====================================================
# POST COMMENT — RBAC
# =====================================================


class TestAddCommentRBAC:
    def test_agency_owner_can_add(self):
        login("owner@agency.com")
        response = add_comment("prj_001", "dlv_003", "1.0", {"content": "Owner comment"})
        assert response.status_code == 201
        client.cookies.clear()

    def test_team_member_can_add(self):
        login("riya@agency.com")
        response = add_comment("prj_001", "dlv_003", "1.0", {"content": "Team member comment"})
        assert response.status_code == 201
        client.cookies.clear()

    def test_client_can_add(self):
        login("client@agency.com")
        response = add_comment("prj_001", "dlv_003", "1.0", {"content": "Client comment"})
        assert response.status_code == 201
        client.cookies.clear()

    def test_non_member_cannot_add(self):
        login("copy@agency.com")
        response = add_comment("prj_003", "dlv_006", "1.0", {"content": "No access"})
        assert response.status_code == 403
        client.cookies.clear()


# =====================================================
# POST COMMENT — SUCCESS
# =====================================================


class TestAddCommentSuccess:
    def test_comment_returns_correct_fields(self):
        login("owner@agency.com")
        response = add_comment("prj_001", "dlv_003", "1.0", {"content": "Field test comment"})
        assert response.status_code == 201
        data = response.json()
        for field in (
            "id",
            "deliverableId",
            "deliverableVersion",
            "userId",
            "userName",
            "content",
            "createdAt",
        ):
            assert field in data, f"Missing field: {field}"
        client.cookies.clear()

    def test_comment_content_matches(self):
        login("owner@agency.com")
        response = add_comment(
            "prj_001",
            "dlv_003",
            "1.0",
            {"content": "Unique content xyz123"},
        )
        assert response.status_code == 201
        assert response.json()["content"] == "Unique content xyz123"
        client.cookies.clear()

    def test_comment_deliverable_fields_match(self):
        login("owner@agency.com")
        response = add_comment(
            "prj_001",
            "dlv_003",
            "1.0",
            {"content": "Deliverable field test"},
        )
        assert response.status_code == 201
        data = response.json()
        assert data["deliverableId"] == "dlv_003"
        assert data["deliverableVersion"] == "1.0"
        client.cookies.clear()

    def test_comment_user_name_is_resolved(self):
        login("owner@agency.com")
        response = add_comment("prj_001", "dlv_003", "1.0", {"content": "Name test"})
        assert response.status_code == 201
        data = response.json()
        assert isinstance(data["userName"], str)
        assert len(data["userName"]) > 0
        client.cookies.clear()


# =====================================================
# POST COMMENT — THREADED REPLIES
# =====================================================


class TestThreadedReplies:
    def test_reply_with_valid_parent_succeeds(self):
        login("owner@agency.com")
        # Create parent comment
        parent = add_comment(
            "prj_001",
            "dlv_003",
            "1.0",
            {"content": "Parent comment for reply test"},
        )
        assert parent.status_code == 201
        parent_id = parent.json()["id"]

        # Create reply
        reply = add_comment(
            "prj_001",
            "dlv_003",
            "1.0",
            {"content": "Reply content", "parentId": parent_id},
        )
        assert reply.status_code == 201
        assert reply.json()["parentId"] == parent_id
        client.cookies.clear()

    def test_reply_with_invalid_parent_returns_404(self):
        login("owner@agency.com")
        response = add_comment(
            "prj_001",
            "dlv_003",
            "1.0",
            {"content": "Bad reply", "parentId": "nonexistent_parent"},
        )
        assert response.status_code == 404
        client.cookies.clear()


# =====================================================
# POST COMMENT — VALIDATION
# =====================================================


class TestAddCommentValidation:
    def test_empty_content_returns_422(self):
        login("owner@agency.com")
        response = add_comment("prj_001", "dlv_003", "1.0", {"content": ""})
        assert response.status_code == 422
        client.cookies.clear()

    def test_missing_content_returns_422(self):
        login("owner@agency.com")
        response = add_comment("prj_001", "dlv_003", "1.0", {})
        assert response.status_code == 422
        client.cookies.clear()
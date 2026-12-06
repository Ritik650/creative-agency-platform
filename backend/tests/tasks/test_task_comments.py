"""
Tests for GET/POST /api/tasks/{task_id}/comments

Tests cover:
- Authentication (401)
- Role-based access control (200 / 403)
- 404 for missing tasks
- Response structure
- Threaded replies with parentId
- Validation (empty content)
- Seed data verification
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def login(email: str, password: str = "123456"):
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, f"Login failed for {email}"


def get_task_comments(task_id: str):
    return client.get(f"/api/tasks/{task_id}/comments")


def add_task_comment(task_id: str, data: dict):
    return client.post(f"/api/tasks/{task_id}/comments", json=data)


# =====================================================
# GET COMMENTS — AUTHENTICATION
# =====================================================


class TestGetCommentsAuthentication:
    def test_unauthenticated_returns_401(self):
        client.cookies.clear()
        response = get_task_comments("tsk_001")
        assert response.status_code == 401

    def test_authenticated_returns_200(self):
        login("owner@agency.com")
        response = get_task_comments("tsk_001")
        assert response.status_code == 200
        client.cookies.clear()


# =====================================================
# GET COMMENTS — 404
# =====================================================


class TestGetCommentsNotFound:
    def test_nonexistent_task_returns_404(self):
        login("owner@agency.com")
        response = get_task_comments("tsk_nonexistent")
        assert response.status_code == 404
        assert response.json()["detail"] == "Task not found"
        client.cookies.clear()


# =====================================================
# GET COMMENTS — RBAC
# =====================================================


class TestGetCommentsRBAC:
    def test_agency_owner_can_access_any_task(self):
        login("owner@agency.com")
        for task_id in ["tsk_001", "tsk_011", "tsk_021"]:
            response = get_task_comments(task_id)
            assert response.status_code == 200, f"Failed for {task_id}"
        client.cookies.clear()

    def test_ops_admin_can_access_any_task(self):
        login("ops@agency.com")
        for task_id in ["tsk_001", "tsk_015"]:
            response = get_task_comments(task_id)
            assert response.status_code == 200, f"Failed for {task_id}"
        client.cookies.clear()

    def test_project_manager_can_access_task_in_managed_project(self):
        login("pm@agency.com")
        response = get_task_comments("tsk_001")
        assert response.status_code == 200
        client.cookies.clear()

    def test_project_manager_cannot_access_task_in_other_project(self):
        login("pm@agency.com")
        response = get_task_comments("tsk_011")
        assert response.status_code == 403
        client.cookies.clear()

    def test_project_manager2_can_access_own_project_task(self):
        login("pm2@agency.com")
        response = get_task_comments("tsk_011")
        assert response.status_code == 200
        client.cookies.clear()

    def test_project_manager2_cannot_access_other_project_task(self):
        login("pm2@agency.com")
        response = get_task_comments("tsk_001")
        assert response.status_code == 403
        client.cookies.clear()

    def test_team_member_can_access_own_assigned_task(self):
        login("copy@agency.com")
        response = get_task_comments("tsk_001")
        assert response.status_code == 200
        client.cookies.clear()

    def test_team_member_cannot_access_other_members_task(self):
        login("copy@agency.com")
        response = get_task_comments("tsk_002")
        assert response.status_code == 403
        client.cookies.clear()

    def test_client_can_access_task_in_own_project(self):
        login("client@agency.com")
        response = get_task_comments("tsk_001")
        assert response.status_code == 200
        client.cookies.clear()

    def test_client_cannot_access_task_in_other_project(self):
        login("client@agency.com")
        response = get_task_comments("tsk_011")
        assert response.status_code == 403
        client.cookies.clear()


# =====================================================
# GET COMMENTS — RESPONSE STRUCTURE
# =====================================================


class TestGetCommentsResponse:
    def test_response_has_comments_key(self):
        login("owner@agency.com")
        data = get_task_comments("tsk_003").json()
        assert "comments" in data
        assert isinstance(data["comments"], list)
        client.cookies.clear()

    def test_comment_item_has_required_fields(self):
        login("owner@agency.com")
        data = get_task_comments("tsk_003").json()
        if len(data["comments"]) > 0:
            cmt = data["comments"][0]
            for field in ("id", "taskId", "userId", "userName", "content", "createdAt"):
                assert field in cmt, f"Missing field: {field}"
        client.cookies.clear()

    def test_comments_ordered_by_created_at_asc(self):
        login("owner@agency.com")
        data = get_task_comments("tsk_003").json()
        comments = data["comments"]
        if len(comments) > 1:
            for i in range(len(comments) - 1):
                assert comments[i]["createdAt"] <= comments[i + 1]["createdAt"]
        client.cookies.clear()

    def test_user_name_is_resolved(self):
        login("owner@agency.com")
        data = get_task_comments("tsk_003").json()
        for cmt in data["comments"]:
            assert isinstance(cmt["userName"], str)
            assert len(cmt["userName"]) > 0
            assert not cmt["userName"].startswith("usr_")
        client.cookies.clear()

    def test_parent_id_is_null_or_string(self):
        login("owner@agency.com")
        data = get_task_comments("tsk_003").json()
        for cmt in data["comments"]:
            assert cmt["parentId"] is None or isinstance(cmt["parentId"], str)
        client.cookies.clear()


# =====================================================
# POST COMMENT — AUTHENTICATION
# =====================================================


class TestAddCommentAuthentication:
    def test_unauthenticated_returns_401(self):
        client.cookies.clear()
        response = add_task_comment("tsk_001", {"content": "Test"})
        assert response.status_code == 401


# =====================================================
# POST COMMENT — RBAC
# =====================================================


class TestAddCommentRBAC:
    def test_agency_owner_can_add(self):
        login("owner@agency.com")
        response = add_task_comment("tsk_006", {"content": "Owner comment"})
        assert response.status_code == 201
        client.cookies.clear()

    def test_project_manager_can_add(self):
        login("pm@agency.com")
        response = add_task_comment("tsk_006", {"content": "PM comment"})
        assert response.status_code == 201
        client.cookies.clear()

    def test_team_member_can_add_own_task(self):
        login("copy@agency.com")
        response = add_task_comment("tsk_001", {"content": "Team member comment"})
        assert response.status_code == 201
        client.cookies.clear()

    def test_team_member_cannot_add_to_other_task(self):
        login("copy@agency.com")
        response = add_task_comment("tsk_002", {"content": "No access"})
        assert response.status_code == 403
        client.cookies.clear()

    def test_client_can_add(self):
        login("client@agency.com")
        response = add_task_comment("tsk_001", {"content": "Client comment"})
        assert response.status_code == 201
        client.cookies.clear()

    def test_client_cannot_add_to_other_project(self):
        login("client@agency.com")
        response = add_task_comment("tsk_011", {"content": "No access"})
        assert response.status_code == 403
        client.cookies.clear()


# =====================================================
# POST COMMENT — SUCCESS
# =====================================================


class TestAddCommentSuccess:
    def test_comment_returns_correct_fields(self):
        login("owner@agency.com")
        response = add_task_comment("tsk_006", {"content": "Field test comment"})
        assert response.status_code == 201
        data = response.json()
        for field in ("id", "taskId", "userId", "userName", "content", "createdAt"):
            assert field in data, f"Missing field: {field}"
        client.cookies.clear()

    def test_comment_content_matches(self):
        login("owner@agency.com")
        response = add_task_comment("tsk_006", {"content": "Unique content xyz123"})
        assert response.status_code == 201
        assert response.json()["content"] == "Unique content xyz123"
        client.cookies.clear()

    def test_comment_task_id_matches(self):
        login("owner@agency.com")
        response = add_task_comment("tsk_006", {"content": "Task ID test"})
        assert response.status_code == 201
        assert response.json()["taskId"] == "tsk_006"
        client.cookies.clear()

    def test_comment_user_name_is_resolved(self):
        login("owner@agency.com")
        response = add_task_comment("tsk_006", {"content": "Name test"})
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
        parent = add_task_comment(
            "tsk_006", {"content": "Parent comment for reply test"}
        )
        assert parent.status_code == 201
        parent_id = parent.json()["id"]

        reply = add_task_comment(
            "tsk_006", {"content": "Reply content", "parentId": parent_id}
        )
        assert reply.status_code == 201
        assert reply.json()["parentId"] == parent_id
        client.cookies.clear()

    def test_reply_with_invalid_parent_returns_404(self):
        login("owner@agency.com")
        response = add_task_comment(
            "tsk_006", {"content": "Bad reply", "parentId": "cmt_nonexistent"}
        )
        assert response.status_code == 404
        client.cookies.clear()

    def test_reply_to_wrong_task_parent_returns_404(self):
        login("owner@agency.com")
        parent = add_task_comment("tsk_006", {"content": "Parent in tsk_006"})
        assert parent.status_code == 201
        parent_id = parent.json()["id"]

        response = add_task_comment(
            "tsk_008", {"content": "Reply to wrong task", "parentId": parent_id}
        )
        assert response.status_code == 404
        client.cookies.clear()


# =====================================================
# POST COMMENT — VALIDATION
# =====================================================


class TestAddCommentValidation:
    def test_empty_content_returns_422(self):
        login("owner@agency.com")
        response = add_task_comment("tsk_006", {"content": ""})
        assert response.status_code == 422
        client.cookies.clear()

    def test_missing_content_returns_422(self):
        login("owner@agency.com")
        response = add_task_comment("tsk_006", {})
        assert response.status_code == 422
        client.cookies.clear()


# =====================================================
# SEED DATA VERIFICATION
# =====================================================


class TestSeedData:
    def test_tsk_003_has_comments(self):
        """tsk_003 has cmt_001 and cmt_002."""
        login("owner@agency.com")
        data = get_task_comments("tsk_003").json()
        comment_ids = [c["id"] for c in data["comments"]]
        assert "cmt_001" in comment_ids
        assert "cmt_002" in comment_ids
        client.cookies.clear()

    def test_tsk_003_comment_001_is_root(self):
        """cmt_001 has no parentId."""
        login("owner@agency.com")
        data = get_task_comments("tsk_003").json()
        cmt_001 = next(c for c in data["comments"] if c["id"] == "cmt_001")
        assert cmt_001["parentId"] is None
        client.cookies.clear()

    def test_tsk_003_comment_002_is_reply(self):
        """cmt_002 is a reply to cmt_001."""
        login("owner@agency.com")
        data = get_task_comments("tsk_003").json()
        cmt_002 = next(c for c in data["comments"] if c["id"] == "cmt_002")
        assert cmt_002["parentId"] == "cmt_001"
        client.cookies.clear()

    def test_tsk_004_has_comments(self):
        """tsk_004 has cmt_003 and cmt_004."""
        login("owner@agency.com")
        data = get_task_comments("tsk_004").json()
        comment_ids = [c["id"] for c in data["comments"]]
        assert "cmt_003" in comment_ids
        assert "cmt_004" in comment_ids
        client.cookies.clear()

    def test_comment_user_names_match_seed(self):
        """Verify userName for known comments."""
        login("owner@agency.com")
        data = get_task_comments("tsk_003").json()
        cmt_001 = next(c for c in data["comments"] if c["id"] == "cmt_001")
        assert cmt_001["userName"] == "Vikram Patel"
        cmt_002 = next(c for c in data["comments"] if c["id"] == "cmt_002")
        assert cmt_002["userName"] == "Arjun Reddy"
        client.cookies.clear()

    def test_task_without_comments_returns_empty_list(self):
        """Task with no comments returns empty list."""
        login("owner@agency.com")
        data = get_task_comments("tsk_028").json()
        assert data["comments"] == []
        client.cookies.clear()

"""
Tests for POST /api/auth/change-password

Covers:
- Success: authenticated user changes their own password
- New password takes effect (old fails, new works at login)
- 400: wrong current_password
- 400: new_password too short (< 6 chars)
- 400: empty new_password
- 401: unauthenticated
- Response structure

Test user: usr_002 (ops@agency.com / "123456") — least used in other test files.

IMPORTANT: Every test that changes the password restores it to "123456"
before returning, so tests remain independent of run order.
"""

from fastapi.testclient import TestClient

from app.auth.jwt import create_access_token
from app.main import app

client = TestClient(app)

TEST_USER_ID    = "usr_002"
TEST_USER_EMAIL = "ops@agency.com"
TEST_USER_ROLE  = "ops_admin"
ORIGINAL_PASS   = "123456"
NEW_PASS        = "Test@1234"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def auth_cookie(user_id: str = TEST_USER_ID, role: str = TEST_USER_ROLE) -> dict:
    token = create_access_token({"sub": user_id, "role": role})
    return {"access_token": token}


def restore_password():
    """Change password back to the original after a test that altered it."""
    client.cookies.update(auth_cookie())
    client.post(
        "/api/auth/change-password",
        json={"current_password": NEW_PASS, "new_password": ORIGINAL_PASS},
    )
    client.cookies.clear()


# ---------------------------------------------------------------------------
# Success
# ---------------------------------------------------------------------------

def test_change_password_success():
    """Authenticated user can change their password."""
    client.cookies.update(auth_cookie())
    response = client.post(
        "/api/auth/change-password",
        json={"current_password": ORIGINAL_PASS, "new_password": NEW_PASS},
    )
    client.cookies.clear()

    assert response.status_code == 200
    assert response.json()["message"] == "Password updated successfully"

    restore_password()


def test_response_has_message_key():
    """Successful response contains the 'message' key."""
    client.cookies.update(auth_cookie())
    response = client.post(
        "/api/auth/change-password",
        json={"current_password": ORIGINAL_PASS, "new_password": NEW_PASS},
    )
    client.cookies.clear()

    assert "message" in response.json()

    restore_password()


# ---------------------------------------------------------------------------
# New password takes effect
# ---------------------------------------------------------------------------

def test_new_password_works_at_login():
    """After a successful change, login with the new password succeeds."""
    client.cookies.update(auth_cookie())
    client.post(
        "/api/auth/change-password",
        json={"current_password": ORIGINAL_PASS, "new_password": NEW_PASS},
    )
    client.cookies.clear()

    login_resp = client.post(
        "/api/auth/login",
        json={"email": TEST_USER_EMAIL, "password": NEW_PASS},
    )
    client.cookies.clear()

    assert login_resp.status_code == 200

    restore_password()


def test_old_password_rejected_after_change():
    """After a successful change, login with the old password returns 401."""
    client.cookies.update(auth_cookie())
    client.post(
        "/api/auth/change-password",
        json={"current_password": ORIGINAL_PASS, "new_password": NEW_PASS},
    )
    client.cookies.clear()

    old_login = client.post(
        "/api/auth/login",
        json={"email": TEST_USER_EMAIL, "password": ORIGINAL_PASS},
    )
    client.cookies.clear()

    assert old_login.status_code == 401

    restore_password()


def test_any_role_can_change_own_password():
    """A team member can change their own password (no role restriction)."""
    client.cookies.update(auth_cookie("usr_005", "team_member"))
    response = client.post(
        "/api/auth/change-password",
        json={"current_password": ORIGINAL_PASS, "new_password": NEW_PASS},
    )
    client.cookies.clear()

    assert response.status_code == 200

    # Restore for usr_005
    client.cookies.update(auth_cookie("usr_005", "team_member"))
    client.post(
        "/api/auth/change-password",
        json={"current_password": NEW_PASS, "new_password": ORIGINAL_PASS},
    )
    client.cookies.clear()


# ---------------------------------------------------------------------------
# 400 — wrong current password
# ---------------------------------------------------------------------------

def test_wrong_current_password_returns_400():
    """Supplying the wrong current password is rejected."""
    client.cookies.update(auth_cookie())
    response = client.post(
        "/api/auth/change-password",
        json={"current_password": "wrongpassword", "new_password": NEW_PASS},
    )
    client.cookies.clear()

    assert response.status_code == 400
    assert "incorrect" in response.json()["detail"].lower()


def test_empty_current_password_returns_400():
    """Empty current_password fails the verification check."""
    client.cookies.update(auth_cookie())
    response = client.post(
        "/api/auth/change-password",
        json={"current_password": "", "new_password": NEW_PASS},
    )
    client.cookies.clear()

    assert response.status_code == 400


# ---------------------------------------------------------------------------
# 400 — new password too short
# ---------------------------------------------------------------------------

def test_new_password_too_short_returns_400():
    """new_password shorter than 6 characters is rejected."""
    client.cookies.update(auth_cookie())
    response = client.post(
        "/api/auth/change-password",
        json={"current_password": ORIGINAL_PASS, "new_password": "abc"},
    )
    client.cookies.clear()

    assert response.status_code == 400
    assert "6 characters" in response.json()["detail"]


def test_new_password_exactly_6_chars_is_accepted():
    """new_password of exactly 6 characters satisfies the minimum."""
    client.cookies.update(auth_cookie())
    response = client.post(
        "/api/auth/change-password",
        json={"current_password": ORIGINAL_PASS, "new_password": "abcdef"},
    )
    client.cookies.clear()

    assert response.status_code == 200

    # Restore
    client.cookies.update(auth_cookie())
    client.post(
        "/api/auth/change-password",
        json={"current_password": "abcdef", "new_password": ORIGINAL_PASS},
    )
    client.cookies.clear()


def test_empty_new_password_returns_400():
    """Empty new_password is rejected (length < 6)."""
    client.cookies.update(auth_cookie())
    response = client.post(
        "/api/auth/change-password",
        json={"current_password": ORIGINAL_PASS, "new_password": ""},
    )
    client.cookies.clear()

    assert response.status_code == 400


# ---------------------------------------------------------------------------
# 422 — missing fields (Pydantic validation)
# ---------------------------------------------------------------------------

def test_missing_current_password_returns_422():
    """Omitting current_password entirely → 422 from Pydantic."""
    client.cookies.update(auth_cookie())
    response = client.post(
        "/api/auth/change-password",
        json={"new_password": NEW_PASS},
    )
    client.cookies.clear()

    assert response.status_code == 422


def test_missing_new_password_returns_422():
    """Omitting new_password entirely → 422 from Pydantic."""
    client.cookies.update(auth_cookie())
    response = client.post(
        "/api/auth/change-password",
        json={"current_password": ORIGINAL_PASS},
    )
    client.cookies.clear()

    assert response.status_code == 422


# ---------------------------------------------------------------------------
# 401 — unauthenticated
# ---------------------------------------------------------------------------

def test_unauthenticated_returns_401():
    """No auth cookie → 401."""
    client.cookies.clear()
    response = client.post(
        "/api/auth/change-password",
        json={"current_password": ORIGINAL_PASS, "new_password": NEW_PASS},
    )
    assert response.status_code == 401

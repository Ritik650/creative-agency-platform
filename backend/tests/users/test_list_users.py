"""
Tests for GET /api/users/

Covers:
- Success: agency_owner, ops_admin, and project_manager get full list
- Role filter, search filter (name + email), pagination
- Response structure: items, total, page, page_size
- 403: team_member, client
- 401: unauthenticated
- Edge cases: invalid role filter, page_size limits

Seed data counts (17 users total):
  agency_owner   : 1  (usr_001)
  ops_admin      : 1  (usr_002)
  project_manager: 2  (usr_003, usr_004)
  team_member    : 10 (usr_005–usr_008, usr_011–usr_016)
  client         : 3  (usr_009, usr_010, usr_017)
"""

from fastapi.testclient import TestClient

from app.auth.jwt import create_access_token
from app.main import app

client = TestClient(app)

TOTAL_USERS = 17


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------


def auth_cookie(user_id: str, role: str) -> dict:
    token = create_access_token({"sub": user_id, "role": role})
    return {"access_token": token}


# ---------------------------------------------------------------------------
# Success — full list
# ---------------------------------------------------------------------------


def test_agency_owner_gets_all_users():
    """Owner receives every user with correct total."""
    client.cookies.update(auth_cookie("usr_001", "agency_owner"))
    response = client.get("/api/users/")
    client.cookies.clear()

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == TOTAL_USERS
    assert len(data["items"]) == TOTAL_USERS


def test_ops_admin_gets_all_users():
    """Ops admin also has full visibility."""
    client.cookies.update(auth_cookie("usr_002", "ops_admin"))
    response = client.get("/api/users/")
    client.cookies.clear()

    assert response.status_code == 200
    assert response.json()["total"] == TOTAL_USERS


# ---------------------------------------------------------------------------
# Response structure
# ---------------------------------------------------------------------------


def test_response_structure():
    """Response has all required top-level keys."""
    client.cookies.update(auth_cookie("usr_001", "agency_owner"))
    response = client.get("/api/users/")
    client.cookies.clear()

    data = response.json()
    for key in ("items", "total", "page", "page_size"):
        assert key in data, f"Missing key: {key}"


def test_item_structure():
    """Each item has the expected fields."""
    client.cookies.update(auth_cookie("usr_001", "agency_owner"))
    response = client.get("/api/users/")
    client.cookies.clear()

    item = response.json()["items"][0]
    for field in ("id", "email", "name", "role", "job_title", "weekly_capacity"):
        assert field in item, f"Missing item field: {field}"


def test_items_ordered_by_name():
    """Items are sorted alphabetically by name."""
    client.cookies.update(auth_cookie("usr_001", "agency_owner"))
    response = client.get("/api/users/")
    client.cookies.clear()

    names = [item["name"] for item in response.json()["items"]]
    assert names == sorted(names)


def test_default_page_values():
    """Default page is 1 and page_size is 20."""
    client.cookies.update(auth_cookie("usr_001", "agency_owner"))
    response = client.get("/api/users/")
    client.cookies.clear()

    data = response.json()
    assert data["page"] == 1
    assert data["page_size"] == 20


# ---------------------------------------------------------------------------
# Role filter
# ---------------------------------------------------------------------------


def test_filter_by_role_team_member():
    """Filtering by team_member returns exactly 10 users."""
    client.cookies.update(auth_cookie("usr_001", "agency_owner"))
    response = client.get("/api/users/", params={"role": "team_member"})
    client.cookies.clear()

    data = response.json()
    assert data["total"] == 10
    assert all(item["role"] == "team_member" for item in data["items"])


def test_filter_by_role_project_manager():
    """Filtering by project_manager returns exactly 2 users."""
    client.cookies.update(auth_cookie("usr_001", "agency_owner"))
    response = client.get("/api/users/", params={"role": "project_manager"})
    client.cookies.clear()

    data = response.json()
    assert data["total"] == 2
    assert all(item["role"] == "project_manager" for item in data["items"])


def test_filter_by_role_client():
    """Filtering by client returns exactly 3 users."""
    client.cookies.update(auth_cookie("usr_001", "agency_owner"))
    response = client.get("/api/users/", params={"role": "client"})
    client.cookies.clear()

    data = response.json()
    assert data["total"] == 3
    assert all(item["role"] == "client" for item in data["items"])


def test_filter_by_nonexistent_role_returns_empty():
    """An unrecognised role value returns 0 results (no error)."""
    client.cookies.update(auth_cookie("usr_001", "agency_owner"))
    response = client.get("/api/users/", params={"role": "superadmin"})
    client.cookies.clear()

    assert response.status_code == 200
    assert response.json()["total"] == 0


# ---------------------------------------------------------------------------
# Search filter
# ---------------------------------------------------------------------------


def test_search_by_name_partial():
    """Search 'Vikram' matches both Vikram Patel and Vikram Singh."""
    client.cookies.update(auth_cookie("usr_001", "agency_owner"))
    response = client.get("/api/users/", params={"search": "Vikram"})
    client.cookies.clear()

    data = response.json()
    assert data["total"] == 2
    names = {item["name"] for item in data["items"]}
    assert "Vikram Patel" in names
    assert "Vikram Singh" in names


def test_search_by_email_partial():
    """Search 'pm' matches pm@agency.com and pm2@agency.com (both contain 'pm')."""
    client.cookies.update(auth_cookie("usr_001", "agency_owner"))
    response = client.get("/api/users/", params={"search": "pm"})
    client.cookies.clear()

    data = response.json()
    assert data["total"] == 2
    emails = {item["email"] for item in data["items"]}
    assert "pm@agency.com" in emails
    assert "pm2@agency.com" in emails


def test_search_is_case_insensitive():
    """Search should be case-insensitive (ILIKE)."""
    client.cookies.update(auth_cookie("usr_001", "agency_owner"))
    r1 = client.get("/api/users/", params={"search": "arjun"})
    r2 = client.get("/api/users/", params={"search": "ARJUN"})
    client.cookies.clear()

    assert r1.json()["total"] == r2.json()["total"] == 1


def test_search_no_match_returns_empty():
    """A search string that matches nothing returns 0 results."""
    client.cookies.update(auth_cookie("usr_001", "agency_owner"))
    response = client.get("/api/users/", params={"search": "xyzzy_not_real"})
    client.cookies.clear()

    assert response.status_code == 200
    assert response.json()["total"] == 0


def test_search_and_role_combined():
    """Combining role + search narrows results correctly."""
    client.cookies.update(auth_cookie("usr_001", "agency_owner"))
    # 'agency.com' is in every email; role=agency_owner → only 1 result
    response = client.get(
        "/api/users/", params={"role": "agency_owner", "search": "agency.com"}
    )
    client.cookies.clear()

    assert response.json()["total"] == 1
    assert response.json()["items"][0]["role"] == "agency_owner"


# ---------------------------------------------------------------------------
# Pagination
# ---------------------------------------------------------------------------


def test_pagination_first_page():
    """page=1, page_size=5 returns 5 items."""
    client.cookies.update(auth_cookie("usr_001", "agency_owner"))
    response = client.get("/api/users/", params={"page": 1, "page_size": 5})
    client.cookies.clear()

    data = response.json()
    assert data["page"] == 1
    assert data["page_size"] == 5
    assert len(data["items"]) == 5
    assert data["total"] == TOTAL_USERS


def test_pagination_second_page():
    """page=2, page_size=5 returns next 5 items (different from page 1)."""
    client.cookies.update(auth_cookie("usr_001", "agency_owner"))
    r1 = client.get("/api/users/", params={"page": 1, "page_size": 5})
    r2 = client.get("/api/users/", params={"page": 2, "page_size": 5})
    client.cookies.clear()

    ids_p1 = {item["id"] for item in r1.json()["items"]}
    ids_p2 = {item["id"] for item in r2.json()["items"]}
    assert ids_p1.isdisjoint(ids_p2), "Pages should not overlap"


def test_pagination_last_page_partial():
    """Last page may have fewer items than page_size."""
    # 17 users, page_size=10 → page 2 has 7
    client.cookies.update(auth_cookie("usr_001", "agency_owner"))
    response = client.get("/api/users/", params={"page": 2, "page_size": 10})
    client.cookies.clear()

    assert len(response.json()["items"]) == 7


def test_pagination_beyond_last_page_returns_empty():
    """Requesting a page past the end returns empty items list."""
    client.cookies.update(auth_cookie("usr_001", "agency_owner"))
    response = client.get("/api/users/", params={"page": 999, "page_size": 20})
    client.cookies.clear()

    data = response.json()
    assert data["items"] == []
    assert data["total"] == TOTAL_USERS  # total is still the real count


def test_page_size_max_boundary():
    """page_size=100 (the max) is accepted."""
    client.cookies.update(auth_cookie("usr_001", "agency_owner"))
    response = client.get("/api/users/", params={"page_size": 100})
    client.cookies.clear()

    assert response.status_code == 200


def test_page_size_over_max_rejected():
    """page_size > 100 is rejected with 422 Unprocessable Entity."""
    client.cookies.update(auth_cookie("usr_001", "agency_owner"))
    response = client.get("/api/users/", params={"page_size": 101})
    client.cookies.clear()

    assert response.status_code == 422


def test_page_zero_rejected():
    """page=0 is rejected with 422 (ge=1 constraint)."""
    client.cookies.update(auth_cookie("usr_001", "agency_owner"))
    response = client.get("/api/users/", params={"page": 0})
    client.cookies.clear()

    assert response.status_code == 422


# ---------------------------------------------------------------------------
# 403 — permission denied
# ---------------------------------------------------------------------------


def test_project_manager_gets_all_users():
    """Project managers can now list all users (needed for project edit dropdowns)."""
    client.cookies.update(auth_cookie("usr_003", "project_manager"))
    response = client.get("/api/users/")
    client.cookies.clear()

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == TOTAL_USERS
    assert len(data["items"]) == TOTAL_USERS


def test_project_manager_can_filter_by_role():
    """Project managers can filter users by role."""
    client.cookies.update(auth_cookie("usr_003", "project_manager"))
    response = client.get("/api/users/", params={"role": "team_member"})
    client.cookies.clear()

    data = response.json()
    assert response.status_code == 200
    assert data["total"] == 10
    assert all(item["role"] == "team_member" for item in data["items"])


def test_team_member_gets_403():
    client.cookies.update(auth_cookie("usr_005", "team_member"))
    response = client.get("/api/users/")
    client.cookies.clear()

    assert response.status_code == 403


def test_client_gets_403():
    client.cookies.update(auth_cookie("usr_009", "client"))
    response = client.get("/api/users/")
    client.cookies.clear()

    assert response.status_code == 403


# ---------------------------------------------------------------------------
# 401 — unauthenticated
# ---------------------------------------------------------------------------


def test_unauthenticated_gets_401():
    client.cookies.clear()
    response = client.get("/api/users/")
    assert response.status_code == 401

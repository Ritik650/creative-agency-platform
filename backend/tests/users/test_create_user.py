"""
Tests for POST /api/users/ (Create User)

Covers:
- Success: agency_owner and ops_admin can create users for each role
- Response structure: id, email, name, role, weekly_capacity, job_title, avatar
- Auto-incrementing ID generation (usr_NNN)
- RBAC: project_manager, team_member, client get 403; unauthenticated gets 401
- Validation: missing required fields, empty name, short password, invalid role,
  negative/zero weekly_capacity, invalid email format
- Business rules: duplicate email returns 409, job_title rejected for non-team_member roles
- Default values: weekly_capacity defaults to 48, job_title defaults to null
- Password is stored (not returned in response)

Seed data: 17 users (usr_001 – usr_017). New users will be created and cleaned up.
"""

from random import choice
from string import ascii_lowercase

from fastapi.testclient import TestClient

from app.auth.jwt import create_access_token
from app.main import app

client = TestClient(app)


def auth_cookie(user_id: str, role: str) -> dict:
    token = create_access_token({"sub": user_id, "role": role})
    return {"access_token": token}


def random_string(length=8):
    return "".join(choice(ascii_lowercase) for _ in range(length))


def create_sample_user(
    email=None,
    password="test1234",
    name=None,
    role="team_member",
    weekly_capacity=48,
    job_title=None,
    avatar=None,
):
    if email is None:
        email = f"test_{random_string(6)}@example.com"
    if name is None:
        name = f"Test User {random_string(4)}"
    payload = {
        "email": email,
        "password": password,
        "name": name,
        "role": role,
        "weekly_capacity": weekly_capacity,
    }
    if job_title is not None:
        payload["job_title"] = job_title
    if avatar is not None:
        payload["avatar"] = avatar
    return client.post("/api/users/", json=payload)


_CREATED_USER_IDS = []


def _create_and_track(**kwargs):
    response = create_sample_user(**kwargs)
    if response.status_code == 201:
        _CREATED_USER_IDS.append(response.json()["id"])
    return response


# ---------------------------------------------------------------------------
# Success — basic creation
# ---------------------------------------------------------------------------


class TestCreateUserSuccess:
    def test_create_user_as_agency_owner(self):
        """Agency owner can create a user."""
        client.cookies.update(auth_cookie("usr_001", "agency_owner"))
        response = _create_and_track()
        client.cookies.clear()
        assert response.status_code == 201

    def test_create_user_as_ops_admin(self):
        """Ops admin can create a user."""
        client.cookies.update(auth_cookie("usr_002", "ops_admin"))
        response = _create_and_track()
        client.cookies.clear()
        assert response.status_code == 201

    def test_create_team_member_with_job_title(self):
        """team_member role can have a job_title."""
        client.cookies.update(auth_cookie("usr_001", "agency_owner"))
        response = _create_and_track(role="team_member", job_title="Frontend Dev")
        client.cookies.clear()
        assert response.status_code == 201
        assert response.json()["job_title"] == "Frontend Dev"

    def test_create_client_role_user(self):
        """Client role user can be created without job_title."""
        client.cookies.update(auth_cookie("usr_001", "agency_owner"))
        response = _create_and_track(role="client")
        client.cookies.clear()
        assert response.status_code == 201
        assert response.json()["role"] == "client"

    def test_create_project_manager_user(self):
        """project_manager role user can be created."""
        client.cookies.update(auth_cookie("usr_001", "agency_owner"))
        response = _create_and_track(role="project_manager")
        client.cookies.clear()
        assert response.status_code == 201
        assert response.json()["role"] == "project_manager"


# ---------------------------------------------------------------------------
# Response structure
# ---------------------------------------------------------------------------


class TestCreateUserResponse:
    def test_response_has_all_fields(self):
        """Created user response contains all expected fields."""
        client.cookies.update(auth_cookie("usr_001", "agency_owner"))
        response = _create_and_track()
        client.cookies.clear()
        data = response.json()
        for field in (
            "id",
            "email",
            "name",
            "role",
            "weekly_capacity",
            "job_title",
            "avatar",
        ):
            assert field in data, f"Missing field: {field}"

    def test_response_excludes_password(self):
        """Password must never appear in the response."""
        client.cookies.update(auth_cookie("usr_001", "agency_owner"))
        response = _create_and_track()
        client.cookies.clear()
        assert "password" not in response.json()

    def test_id_format(self):
        """Generated ID follows usr_NNN pattern."""
        client.cookies.update(auth_cookie("usr_001", "agency_owner"))
        response = _create_and_track()
        client.cookies.clear()
        user_id = response.json()["id"]
        assert user_id.startswith("usr_")
        assert len(user_id.split("_")[1]) == 3

    def test_email_matches_input(self):
        """Returned email matches the input."""
        email = f"exact_{random_string(4)}@test.com"
        client.cookies.update(auth_cookie("usr_001", "agency_owner"))
        response = _create_and_track(email=email)
        client.cookies.clear()
        assert response.json()["email"] == email

    def test_name_matches_input(self):
        """Returned name matches the input."""
        name = f"Specific Name {random_string(4)}"
        client.cookies.update(auth_cookie("usr_001", "agency_owner"))
        response = _create_and_track(name=name)
        client.cookies.clear()
        assert response.json()["name"] == name


# ---------------------------------------------------------------------------
# Default values
# ---------------------------------------------------------------------------


class TestCreateUserDefaults:
    def test_weekly_capacity_defaults_to_48(self):
        """weekly_capacity defaults to 48 when not provided."""
        client.cookies.update(auth_cookie("usr_001", "agency_owner"))
        payload = {
            "email": f"default_{random_string(4)}@test.com",
            "password": "test1234",
            "name": "Default Capacity User",
            "role": "team_member",
        }
        response = client.post("/api/users/", json=payload)
        client.cookies.clear()
        if response.status_code == 201:
            _CREATED_USER_IDS.append(response.json()["id"])
        assert response.status_code == 201
        assert response.json()["weekly_capacity"] == 48

    def test_job_title_defaults_to_null(self):
        """job_title is null when not provided."""
        client.cookies.update(auth_cookie("usr_001", "agency_owner"))
        response = _create_and_track(role="team_member")
        client.cookies.clear()
        assert response.json()["job_title"] is None

    def test_avatar_defaults_to_null(self):
        """avatar is null when not provided."""
        client.cookies.update(auth_cookie("usr_001", "agency_owner"))
        response = _create_and_track()
        client.cookies.clear()
        assert response.json()["avatar"] is None


# ---------------------------------------------------------------------------
# RBAC — 403 forbidden
# ---------------------------------------------------------------------------


class TestCreateUserAuthorization:
    def test_project_manager_forbidden(self):
        client.cookies.update(auth_cookie("usr_003", "project_manager"))
        response = create_sample_user()
        client.cookies.clear()
        assert response.status_code == 403
        assert "agency owners and ops admins" in response.json()["detail"].lower()

    def test_team_member_forbidden(self):
        client.cookies.update(auth_cookie("usr_005", "team_member"))
        response = create_sample_user()
        client.cookies.clear()
        assert response.status_code == 403

    def test_client_forbidden(self):
        client.cookies.update(auth_cookie("usr_009", "client"))
        response = create_sample_user()
        client.cookies.clear()
        assert response.status_code == 403

    def test_unauthenticated_returns_401(self):
        client.cookies.clear()
        response = create_sample_user()
        assert response.status_code == 401


# ---------------------------------------------------------------------------
# Validation — 422
# ---------------------------------------------------------------------------


class TestCreateUserValidation:
    def test_missing_email(self):
        client.cookies.update(auth_cookie("usr_001", "agency_owner"))
        response = client.post(
            "/api/users/",
            json={"password": "test1234", "name": "No Email", "role": "team_member"},
        )
        client.cookies.clear()
        assert response.status_code == 422

    def test_missing_password(self):
        client.cookies.update(auth_cookie("usr_001", "agency_owner"))
        response = client.post(
            "/api/users/",
            json={
                "email": f"no_pw_{random_string(4)}@test.com",
                "name": "No PW",
                "role": "team_member",
            },
        )
        client.cookies.clear()
        assert response.status_code == 422

    def test_missing_name(self):
        client.cookies.update(auth_cookie("usr_001", "agency_owner"))
        response = client.post(
            "/api/users/",
            json={
                "email": f"no_name_{random_string(4)}@test.com",
                "password": "test1234",
                "role": "team_member",
            },
        )
        client.cookies.clear()
        assert response.status_code == 422

    def test_missing_role(self):
        client.cookies.update(auth_cookie("usr_001", "agency_owner"))
        response = client.post(
            "/api/users/",
            json={
                "email": f"no_role_{random_string(4)}@test.com",
                "password": "test1234",
                "name": "No Role",
            },
        )
        client.cookies.clear()
        assert response.status_code == 422

    def test_empty_name(self):
        client.cookies.update(auth_cookie("usr_001", "agency_owner"))
        response = create_sample_user(name="   ")
        client.cookies.clear()
        assert response.status_code == 422

    def test_short_password(self):
        client.cookies.update(auth_cookie("usr_001", "agency_owner"))
        response = create_sample_user(password="ab")
        client.cookies.clear()
        assert response.status_code == 422

    def test_invalid_role(self):
        client.cookies.update(auth_cookie("usr_001", "agency_owner"))
        response = create_sample_user(role="superadmin")
        client.cookies.clear()
        assert response.status_code == 422

    def test_invalid_email_format(self):
        client.cookies.update(auth_cookie("usr_001", "agency_owner"))
        response = create_sample_user(email="not-an-email")
        client.cookies.clear()
        assert response.status_code == 422

    def test_zero_weekly_capacity(self):
        client.cookies.update(auth_cookie("usr_001", "agency_owner"))
        response = create_sample_user(weekly_capacity=0)
        client.cookies.clear()
        assert response.status_code == 422

    def test_negative_weekly_capacity(self):
        client.cookies.update(auth_cookie("usr_001", "agency_owner"))
        response = create_sample_user(weekly_capacity=-5)
        client.cookies.clear()
        assert response.status_code == 422


# ---------------------------------------------------------------------------
# Business rules
# ---------------------------------------------------------------------------


class TestCreateUserBusinessRules:
    def test_duplicate_email_returns_409(self):
        """Creating a user with an existing email returns 409."""
        email = f"dup_{random_string(4)}@test.com"
        client.cookies.update(auth_cookie("usr_001", "agency_owner"))
        first = _create_and_track(email=email)
        assert first.status_code == 201

        second = create_sample_user(email=email)
        client.cookies.clear()
        assert second.status_code == 409
        assert "already exists" in second.json()["detail"].lower()

    def test_duplicate_seed_email_returns_409(self):
        """Creating a user with a seed data email returns 409."""
        client.cookies.update(auth_cookie("usr_001", "agency_owner"))
        response = create_sample_user(email="owner@agency.com")
        client.cookies.clear()
        assert response.status_code == 409

    def test_job_title_for_non_team_member_rejected(self):
        """job_title on a non-team_member role returns 422."""
        client.cookies.update(auth_cookie("usr_001", "agency_owner"))
        response = create_sample_user(role="client", job_title="Should Fail")
        client.cookies.clear()
        assert response.status_code == 422
        assert "job_title" in response.json()["detail"].lower()

    def test_job_title_for_project_manager_rejected(self):
        """job_title on project_manager returns 422."""
        client.cookies.update(auth_cookie("usr_001", "agency_owner"))
        response = create_sample_user(role="project_manager", job_title="Manager")
        client.cookies.clear()
        assert response.status_code == 422

    def test_job_title_for_ops_admin_rejected(self):
        """job_title on ops_admin returns 422."""
        client.cookies.update(auth_cookie("usr_001", "agency_owner"))
        response = create_sample_user(role="ops_admin", job_title="Admin")
        client.cookies.clear()
        assert response.status_code == 422

    def test_custom_weekly_capacity(self):
        """Custom weekly_capacity is stored correctly."""
        client.cookies.update(auth_cookie("usr_001", "agency_owner"))
        response = _create_and_track(weekly_capacity=40)
        client.cookies.clear()
        assert response.status_code == 201
        assert response.json()["weekly_capacity"] == 40

    def test_avatar_stored(self):
        """Avatar URL is stored when provided."""
        client.cookies.update(auth_cookie("usr_001", "agency_owner"))
        response = _create_and_track(avatar="https://example.com/avatar.png")
        client.cookies.clear()
        assert response.status_code == 201
        assert response.json()["avatar"] == "https://example.com/avatar.png"


# ---------------------------------------------------------------------------
# ID generation
# ---------------------------------------------------------------------------


class TestCreateUserIdGeneration:
    def test_ids_are_sequential(self):
        """Each created user gets the next sequential ID."""
        client.cookies.update(auth_cookie("usr_001", "agency_owner"))
        r1 = _create_and_track()
        r2 = _create_and_track()
        client.cookies.clear()

        assert r1.status_code == 201
        assert r2.status_code == 201

        id1_num = int(r1.json()["id"].split("_")[1])
        id2_num = int(r2.json()["id"].split("_")[1])
        assert id2_num == id1_num + 1

    def test_created_user_appears_in_list(self):
        """Newly created user appears in the user list."""
        client.cookies.update(auth_cookie("usr_001", "agency_owner"))
        created = _create_and_track()
        created_id = created.json()["id"]

        listed = client.get("/api/users/", params={"page_size": 100})
        client.cookies.clear()

        assert listed.status_code == 200
        ids = [item["id"] for item in listed.json()["items"]]
        assert created_id in ids


# ---------------------------------------------------------------------------
# Cleanup — remove all test-created users after the module
# ---------------------------------------------------------------------------


def teardown_module():
    """Delete all users created during this test module."""
    from sqlalchemy import text

    from app.db.database import SessionLocal

    if not _CREATED_USER_IDS:
        return

    with SessionLocal() as db:
        for uid in _CREATED_USER_IDS:
            db.execute(
                text("DELETE FROM project_team_members WHERE user_id = :id"),
                {"id": uid},
            )
        for uid in _CREATED_USER_IDS:
            db.execute(text("DELETE FROM users WHERE id = :id"), {"id": uid})
        db.commit()

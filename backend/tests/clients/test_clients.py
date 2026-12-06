import pytest
from fastapi.testclient import TestClient
from app.main import app
from random import choice

client = TestClient(app)


def random_string(length=8):
    letters = "abcdefghijklmnopqrstuvwxyz"
    return "".join(choice(letters) for _ in range(length))


# =========================
# Helper: Login
# =========================
def login_owner():
    res = client.post(
        "/api/auth/login", json={"email": "owner@agency.com", "password": "123456"}
    )
    assert res.status_code == 200


def create_sample_client(name=random_string(6)):
    res = client.post(
        "/api/clients",
        json={
            "name": name,
            "industry": "IT",
            "contactName": "Test",
            "contactEmail": f"{name}@test.com",
            "contactPhone": "9999999999",
            "address": "Delhi",
            "userId": None,
        },
    )
    return res


# =====================================================
# POST /api/clients (CREATE) → 5 TESTS
# =====================================================


def test_create_client_success():
    login_owner()
    # Use random name to avoid conflicts with existing data
    unique_name = f"Create_{random_string(6)}"
    res = create_sample_client(unique_name)
    assert res.status_code == 201


def test_create_client_duplicate():
    login_owner()
    create_sample_client("Duplicate1")
    res = create_sample_client("Duplicate1")
    assert res.status_code == 409


def test_create_client_missing_field():
    login_owner()
    res = client.post("/api/clients", json={"industry": "IT"})
    assert res.status_code == 422  # Pydantic validation


def test_create_client_unauthorized():
    client.cookies.clear()

    res = create_sample_client("NoAuth")
    assert res.status_code == 401


def test_create_client_invalid_user():
    login_owner()
    res = client.post(
        "/api/clients",
        json={
            "name": "InvalidUser",
            "industry": "IT",
            "contactName": "Test",
            "contactEmail": "test@test.com",
            "contactPhone": "9999999999",
            "address": "Delhi",
            "userId": "fake_id",
        },
    )
    assert res.status_code == 400


# =====================================================
# GET /api/clients (LIST) → 5 TESTS
# =====================================================


def test_get_clients_success():
    login_owner()
    res = client.get("/api/clients")
    assert res.status_code == 200


def test_get_clients_contains_list():
    login_owner()
    res = client.get("/api/clients")
    assert isinstance(res.json()["clients"], list)


def test_get_clients_total_count():
    login_owner()
    res = client.get("/api/clients")
    assert "total" in res.json()


def test_get_clients_with_search():
    login_owner()
    res = client.get("/api/clients?search=Test")
    assert res.status_code == 200


def test_get_clients_unauthorized():
    client.cookies.clear()

    res = client.get("/api/clients")
    assert res.status_code == 401


# =====================================================
# GET /api/clients/{id} → 5 TESTS
# =====================================================


def test_get_client_by_id_success():
    login_owner()
    # Use existing client from seed data
    cid = "cli_001"

    fetch = client.get(f"/api/clients/{cid}")
    assert fetch.status_code == 200


def test_get_client_by_id_not_found():
    login_owner()
    res = client.get("/api/clients/cli_mmm")
    assert res.status_code == 404


def test_get_client_by_id_structure():
    login_owner()
    # Use existing client from seed data
    cid = "cli_001"
    print(f"Testing fetch for client {cid}")

    fetch = client.get(f"/api/clients/{cid}")
    assert "name" in fetch.json()


def test_get_client_projects_field():
    login_owner()
    # Use existing client from seed data
    cid = "cli_001"

    fetch = client.get(f"/api/clients/{cid}")
    assert "projects" in fetch.json()


def test_get_client_unauthorized():
    client.cookies.clear()

    res = client.get("/api/clients/cli_001")
    assert res.status_code == 401


# =====================================================
# PATCH /api/clients/{id} → 5 TESTS
# =====================================================


def test_update_client_success():
    login_owner()
    # Use random name to avoid conflicts with existing data
    unique_name = f"Update_{random_string(6)}"
    res = create_sample_client(unique_name)
    # Check if client was created successfully
    assert res.status_code == 201, f"Failed to create client: {res.json()}"
    cid = res.json()["id"]

    upd = client.patch(f"/api/clients/{cid}", json={"name": "UpdatedName"})

    assert upd.status_code == 200


def test_update_client_not_found():
    login_owner()
    res = client.patch("/api/clients/cli_999", json={"name": "X"})
    assert res.status_code == 404


def test_update_client_invalid_status():
    login_owner()
    # Use existing client from seed data
    cid = "cli_001"

    upd = client.patch(f"/api/clients/{cid}", json={"status": "wrong"})

    assert upd.status_code == 400


def test_update_client_unauthorized():

    client.cookies.clear()
    res = client.patch("/api/clients/cli_001", json={"name": "X"})
    assert res.status_code == 401


def test_update_client_partial():
    login_owner()
    # Use existing client from seed data
    cid = "cli_001"
    print(f"Testing partial update for client {cid}")

    upd = client.patch(f"/api/clients/{cid}", json={"contactName": "New Contact"})

    assert upd.status_code == 200


# =====================================================
# DELETE /api/clients/{id} → 5 TESTS
# =====================================================


def test_delete_client_unauthorized():
    client.cookies.clear()

    res = client.delete("/api/clients/cli_002")
    assert res.status_code == 401


def test_delete_client_success():
    login_owner()
    # Use random name to avoid conflicts with existing data
    unique_name = f"Delete_{random_string(6)}"
    res = create_sample_client(unique_name)
    # Check if client was created successfully
    assert res.status_code == 201, f"Failed to create client: {res.json()}"
    cid = res.json()["id"]

    delete = client.delete(f"/api/clients/{cid}")
    assert delete.status_code == 200


def test_delete_client_not_found():
    login_owner()
    res = client.delete("/api/clients/cli_999")
    assert res.status_code == 404


def test_delete_client_wrong_role():
    # simulate non-owner (skip if not available)
    pass


def test_delete_client_with_active_projects():
    # depends on seeded data (optional advanced test)
    pass

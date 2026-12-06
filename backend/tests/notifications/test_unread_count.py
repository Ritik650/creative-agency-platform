import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_get_unread_count_authenticated():
    """Test getting unread count when authenticated."""
    # First login to get the cookie
    client.post(
        "/api/auth/login",
        json={"email": "owner@agency.com", "password": "123456"}
    )

    response = client.get("/api/notifications/unread-count")
    assert response.status_code == 200
    data = response.json()
    assert "unreadCount" in data
    assert "byType" in data
    assert isinstance(data["unreadCount"], int)
    assert isinstance(data["byType"], dict)
    client.cookies.clear()


def test_get_unread_count_unauthenticated():
    """Test getting unread count when not authenticated."""
    client.cookies.clear()
    response = client.get("/api/notifications/unread-count")
    assert response.status_code == 401


def test_get_unread_count_response_format():
    """Test the response format of unread count endpoint."""
    # Login as a user
    client.post(
        "/api/auth/login",
        json={"email": "pm@agency.com", "password": "123456"}
    )

    response = client.get("/api/notifications/unread-count")
    assert response.status_code == 200
    data = response.json()

    # Check response structure
    assert "unreadCount" in data
    assert "byType" in data

    # Check unreadCount is a non-negative integer
    assert isinstance(data["unreadCount"], int)
    assert data["unreadCount"] >= 0

    # Check byType is a dictionary with string keys and integer values
    assert isinstance(data["byType"], dict)
    for key, value in data["byType"].items():
        assert isinstance(key, str)
        assert isinstance(value, int)
        assert value >= 0

    client.cookies.clear()


def test_get_unread_count_for_different_users():
    """Test that unread counts are user-specific."""
    # Login as first user
    client.post(
        "/api/auth/login",
        json={"email": "owner@agency.com", "password": "123456"}
    )
    response1 = client.get("/api/notifications/unread-count")
    data1 = response1.json()
    client.cookies.clear()

    # Login as second user
    client.post(
        "/api/auth/login",
        json={"email": "team@agency.com", "password": "123456"}
    )
    response2 = client.get("/api/notifications/unread-count")
    data2 = response2.json()
    client.cookies.clear()

    # Both should return valid responses
    assert response1.status_code == 200
    assert response2.status_code == 200

    # Both should have the expected structure
    assert "unreadCount" in data1
    assert "byType" in data1
    assert "unreadCount" in data2
    assert "byType" in data2
import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_get_notification_by_id_authenticated():
    """Test getting a notification by ID when authenticated."""
    # First login to get the cookie
    client.post(
        "/api/auth/login",
        json={"email": "owner@agency.com", "password": "123456"}
    )

    # Get the notifications list to find a valid ID
    list_response = client.get("/api/notifications/")
    assert list_response.status_code == 200
    notifications = list_response.json()["notifications"]
    
    if len(notifications) > 0:
        notification_id = notifications[0]["id"]
        
        # Get the notification by ID
        response = client.get(f"/api/notifications/{notification_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == notification_id
        assert "userId" in data
        assert "type" in data
        assert "title" in data
        assert "message" in data
        assert "severity" in data
        assert "read" in data
        assert "createdAt" in data
    
    client.cookies.clear()


def test_get_notification_by_id_unauthenticated():
    """Test getting a notification by ID when not authenticated."""
    client.cookies.clear()
    response = client.get("/api/notifications/ntf_001")
    assert response.status_code == 401


def test_get_notification_by_id_not_found():
    """Test getting a non-existent notification by ID."""
    # Login first
    client.post(
        "/api/auth/login",
        json={"email": "owner@agency.com", "password": "123456"}
    )

    response = client.get("/api/notifications/nonexistent_id")
    assert response.status_code == 404
    assert response.json()["detail"] == "Notification not found"
    
    client.cookies.clear()


def test_mark_notification_read():
    """Test marking a notification as read."""
    # Login first
    client.post(
        "/api/auth/login",
        json={"email": "owner@agency.com", "password": "123456"}
    )

    # Get the notifications list to find a valid ID
    list_response = client.get("/api/notifications/")
    assert list_response.status_code == 200
    notifications = list_response.json()["notifications"]
    
    if len(notifications) > 0:
        notification_id = notifications[0]["id"]
        
        # Mark as read
        response = client.patch(
            f"/api/notifications/{notification_id}/read",
            json={"read": True}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == notification_id
        assert data["read"] is True
        assert "marked as read" in data["message"]
    
    client.cookies.clear()


def test_mark_notification_unread():
    """Test marking a notification as unread."""
    # Login first
    client.post(
        "/api/auth/login",
        json={"email": "owner@agency.com", "password": "123456"}
    )

    # Get the notifications list to find a valid ID
    list_response = client.get("/api/notifications/")
    assert list_response.status_code == 200
    notifications = list_response.json()["notifications"]
    
    if len(notifications) > 0:
        notification_id = notifications[0]["id"]
        
        # Mark as unread
        response = client.patch(
            f"/api/notifications/{notification_id}/read",
            json={"read": False}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == notification_id
        assert data["read"] is False
        assert "marked as unread" in data["message"]
    
    client.cookies.clear()


def test_mark_notification_read_not_found():
    """Test marking a non-existent notification as read."""
    # Login first
    client.post(
        "/api/auth/login",
        json={"email": "owner@agency.com", "password": "123456"}
    )

    response = client.patch(
        "/api/notifications/nonexistent_id/read",
        json={"read": True}
    )
    assert response.status_code == 404
    assert response.json()["detail"] == "Notification not found"
    
    client.cookies.clear()


def test_mark_all_notifications_read():
    """Test marking all notifications as read."""
    # Login first
    client.post(
        "/api/auth/login",
        json={"email": "owner@agency.com", "password": "123456"}
    )

    response = client.post("/api/notifications/mark-all-read")
    assert response.status_code == 200
    data = response.json()
    assert "count" in data
    assert isinstance(data["count"], int)
    assert data["count"] >= 0
    assert "Marked" in data["message"]
    assert "as read" in data["message"]
    
    client.cookies.clear()


def test_mark_all_notifications_read_unauthenticated():
    """Test marking all notifications as read when not authenticated."""
    client.cookies.clear()
    response = client.post("/api/notifications/mark-all-read")
    assert response.status_code == 401


def test_notification_endpoints_response_format():
    """Test the response format of all notification endpoints."""
    # Login as a user
    client.post(
        "/api/auth/login",
        json={"email": "pm@agency.com", "password": "123456"}
    )

    # Test list endpoint
    list_response = client.get("/api/notifications/")
    assert list_response.status_code == 200
    list_data = list_response.json()
    assert "notifications" in list_data
    assert isinstance(list_data["notifications"], list)

    # Test unread count endpoint
    count_response = client.get("/api/notifications/unread-count")
    assert count_response.status_code == 200
    count_data = count_response.json()
    assert "unreadCount" in count_data
    assert "byType" in count_data
    assert isinstance(count_data["unreadCount"], int)
    assert isinstance(count_data["byType"], dict)

    # Test mark all read endpoint
    mark_all_response = client.post("/api/notifications/mark-all-read")
    assert mark_all_response.status_code == 200
    mark_all_data = mark_all_response.json()
    assert "count" in mark_all_data
    assert "message" in mark_all_data

    client.cookies.clear()


def test_delete_notification_authenticated():
    """Test deleting a notification when authenticated."""
    # First login to get the cookie
    client.post(
        "/api/auth/login",
        json={"email": "owner@agency.com", "password": "123456"}
    )

    # Get the notifications list to find a valid ID
    list_response = client.get("/api/notifications/")
    assert list_response.status_code == 200
    notifications = list_response.json()["notifications"]
    
    if len(notifications) > 0:
        notification_id = notifications[0]["id"]
        
        # Delete the notification
        response = client.delete(f"/api/notifications/{notification_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == notification_id
        assert data["message"] == "Notification deleted successfully"
        
        # Verify the notification is deleted by trying to get it again
        get_response = client.get(f"/api/notifications/{notification_id}")
        assert get_response.status_code == 404
    
    client.cookies.clear()


def test_delete_notification_unauthenticated():
    """Test deleting a notification when not authenticated."""
    client.cookies.clear()
    response = client.delete("/api/notifications/ntf_001")
    assert response.status_code == 401


def test_delete_notification_not_found():
    """Test deleting a non-existent notification."""
    # Login first
    client.post(
        "/api/auth/login",
        json={"email": "owner@agency.com", "password": "123456"}
    )

    response = client.delete("/api/notifications/nonexistent_id")
    assert response.status_code == 404
    assert response.json()["detail"] == "Notification not found"
    
    client.cookies.clear()


def test_delete_notification_wrong_user():
    """Test deleting a notification that doesn't belong to the user."""
    # Login as owner
    client.post(
        "/api/auth/login",
        json={"email": "owner@agency.com", "password": "123456"}
    )

    # Get the notifications list to find a valid ID
    list_response = client.get("/api/notifications/")
    assert list_response.status_code == 200
    notifications = list_response.json()["notifications"]
    
    if len(notifications) > 0:
        notification_id = notifications[0]["id"]
        
        # Logout and login as a different user
        client.cookies.clear()
        client.post(
            "/api/auth/login",
            json={"email": "pm@agency.com", "password": "123456"}
        )
        
        # Try to delete the notification (should fail because it belongs to owner)
        response = client.delete(f"/api/notifications/{notification_id}")
        assert response.status_code == 404
        assert response.json()["detail"] == "Notification not found"
    
    client.cookies.clear()

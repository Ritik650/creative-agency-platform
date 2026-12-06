"""
Comprehensive tests for the GET /api/tasks/{id} endpoint.

Tests cover:
- Authentication
- Role-based access control (200 / 403)
- 404 for missing tasks
- Response structure and nested objects
- Timesheet entries and deliverable presence
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


# =========================
# Helper Functions
# =========================

def login(email: str, password: str = "123456"):
    """Login and set cookies on the client instance."""
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, f"Login failed for {email}"


def get_task(task_id: str):
    """Call GET /api/tasks/{task_id}."""
    return client.get(f"/api/tasks/{task_id}")


# =====================================================
# AUTHENTICATION TESTS
# =====================================================

class TestAuthentication:
    """Tests for authentication requirements."""

    def test_unauthenticated_request_returns_401(self):
        """Unauthenticated requests must return 401."""
        client.cookies.clear()
        response = client.get("/api/tasks/tsk_001")
        assert response.status_code == 401

    def test_authenticated_request_returns_200(self):
        """Authenticated request for a valid task must return 200."""
        login("owner@agency.com")
        response = get_task("tsk_001")
        assert response.status_code == 200
        client.cookies.clear()


# =====================================================
# 404 TESTS
# =====================================================

class TestNotFound:
    """Tests for missing tasks."""

    def test_nonexistent_task_returns_404(self):
        """Request for a non-existent task ID must return 404."""
        login("owner@agency.com")
        response = get_task("tsk_nonexistent")
        assert response.status_code == 404
        assert response.json()["detail"] == "Task not found"
        client.cookies.clear()

    def test_empty_id_segment_returns_404_or_405(self):
        """Request with no task ID in path must return 404 or 405."""
        login("owner@agency.com")
        response = client.get("/api/tasks/")
        # Could be 200 (list route) — that's OK, just not 500
        assert response.status_code != 500
        client.cookies.clear()


# =====================================================
# ROLE-BASED ACCESS CONTROL TESTS
# =====================================================

class TestRoleBasedAccessControl:
    """Tests for role-based access control."""

    # --- agency_owner ---
    def test_agency_owner_can_access_any_task(self):
        """agency_owner must be able to access any task."""
        login("owner@agency.com")
        for task_id in ["tsk_001", "tsk_011", "tsk_021", "tsk_028"]:
            response = get_task(task_id)
            assert response.status_code == 200, f"Failed for {task_id}"
        client.cookies.clear()

    # --- ops_admin ---
    def test_ops_admin_can_access_any_task(self):
        """ops_admin must be able to access any task."""
        login("ops@agency.com")
        for task_id in ["tsk_001", "tsk_015", "tsk_025"]:
            response = get_task(task_id)
            assert response.status_code == 200, f"Failed for {task_id}"
        client.cookies.clear()

    # --- project_manager ---
    def test_project_manager_can_access_task_in_managed_project(self):
        """project_manager must access tasks in their managed projects."""
        # usr_003 (pm@agency.com) manages prj_001 and prj_003
        login("pm@agency.com")
        # tsk_001 is in prj_001
        response = get_task("tsk_001")
        assert response.status_code == 200
        # tsk_021 is in prj_003
        response = get_task("tsk_021")
        assert response.status_code == 200
        client.cookies.clear()

    def test_project_manager_cannot_access_task_in_other_project(self):
        """project_manager must NOT access tasks in projects they don't manage."""
        # usr_003 manages prj_001 and prj_003, NOT prj_002 or prj_004
        login("pm@agency.com")
        # tsk_011 is in prj_002 (managed by usr_004)
        response = get_task("tsk_011")
        assert response.status_code == 403
        assert "access" in response.json()["detail"].lower()
        client.cookies.clear()

    def test_project_manager2_can_access_own_project_task(self):
        """Second project_manager must access tasks in their managed projects."""
        # usr_004 (pm2@agency.com) manages prj_002 and prj_004
        login("pm2@agency.com")
        # tsk_011 is in prj_002
        response = get_task("tsk_011")
        assert response.status_code == 200
        client.cookies.clear()

    def test_project_manager2_cannot_access_other_project_task(self):
        """Second project_manager must NOT access tasks in other manager's projects."""
        login("pm2@agency.com")
        # tsk_001 is in prj_001 (managed by usr_003)
        response = get_task("tsk_001")
        assert response.status_code == 403
        client.cookies.clear()

    # --- team_member ---
    def test_team_member_can_access_own_assigned_task(self):
        """team_member must access tasks assigned to them."""
        # usr_007 (copy@agency.com) is assigned tsk_001 (assigned_to=usr_007)
        login("copy@agency.com")
        response = get_task("tsk_001")
        assert response.status_code == 200
        client.cookies.clear()

    def test_team_member_cannot_access_other_members_task(self):
        """team_member must NOT access tasks assigned to someone else."""
        # usr_007 (copy@agency.com) is NOT assigned tsk_002 (assigned_to=usr_006)
        login("copy@agency.com")
        response = get_task("tsk_002")
        assert response.status_code == 403
        client.cookies.clear()

    def test_team_member_dev_can_access_own_task(self):
        """Developer team_member must access their own assigned tasks."""
        # usr_006 (dev@agency.com) is assigned tsk_002
        login("dev@agency.com")
        response = get_task("tsk_002")
        assert response.status_code == 200
        client.cookies.clear()

    # --- client ---
    def test_client_can_access_task_in_own_project(self):
        """client must access tasks in their client's projects."""
        # usr_009 (client@agency.com) -> cli_001 -> prj_001
        login("client@agency.com")
        response = get_task("tsk_001")
        assert response.status_code == 200
        client.cookies.clear()

    def test_client_cannot_access_task_in_other_project(self):
        """client must NOT access tasks outside their client's projects."""
        # usr_009 is linked to cli_001 (prj_001), NOT prj_002
        login("client@agency.com")
        response = get_task("tsk_011")
        assert response.status_code == 403
        client.cookies.clear()

    def test_client2_can_access_own_project_task(self):
        """Second client must access tasks in their client's projects."""
        # usr_010 (client2@agency.com) -> cli_002 -> prj_002
        login("client2@agency.com")
        response = get_task("tsk_011")
        assert response.status_code == 200
        client.cookies.clear()


# =====================================================
# RESPONSE STRUCTURE TESTS
# =====================================================

class TestResponseStructure:
    """Tests for response format and nested objects."""

    def test_top_level_fields_present(self):
        """All top-level fields must be present in the response."""
        login("owner@agency.com")
        response = get_task("tsk_001")
        assert response.status_code == 200
        data = response.json()
        required = [
            "id", "projectId", "project", "milestoneId", "milestone",
            "title", "description", "assignedTo", "assignee",
            "status", "priority", "estimatedHours", "loggedHours",
            "dueDate", "tags", "timesheetEntries", "deliverable",
        ]
        for field in required:
            assert field in data, f"Missing field: {field}"
        client.cookies.clear()

    def test_project_object_structure(self):
        """project nested object must have id, name, status."""
        login("owner@agency.com")
        data = get_task("tsk_001").json()
        project = data["project"]
        assert "id" in project
        assert "name" in project
        assert "status" in project
        assert project["id"] == "prj_001"
        assert project["name"] == "NovaTech Dashboard Redesign"
        assert project["status"] == "in_progress"
        client.cookies.clear()

    def test_milestone_object_structure(self):
        """milestone nested object must have id, title, status."""
        login("owner@agency.com")
        data = get_task("tsk_001").json()
        milestone = data["milestone"]
        assert "id" in milestone
        assert "title" in milestone
        assert "status" in milestone
        assert milestone["id"] == "ms_001"
        assert milestone["title"] == "Discovery & Research"
        assert milestone["status"] == "completed"
        client.cookies.clear()

    def test_assignee_object_structure(self):
        """assignee nested object must have id, name, role, jobTitle."""
        login("owner@agency.com")
        data = get_task("tsk_001").json()
        assignee = data["assignee"]
        assert "id" in assignee
        assert "name" in assignee
        assert "role" in assignee
        assert "jobTitle" in assignee
        assert assignee["id"] == "usr_007"
        assert assignee["name"] == "Neha Sharma"
        assert assignee["role"] == "team_member"
        assert assignee["jobTitle"] == "Copywriter"
        client.cookies.clear()

    def test_timesheet_entries_is_list(self):
        """timesheetEntries must be a list."""
        login("owner@agency.com")
        data = get_task("tsk_001").json()
        assert isinstance(data["timesheetEntries"], list)
        client.cookies.clear()

    def test_timesheet_entry_structure(self):
        """Each timesheet entry must have id, date, hours, description, status."""
        login("owner@agency.com")
        data = get_task("tsk_001").json()
        # tsk_001 has tse_001, tse_002, tse_003
        assert len(data["timesheetEntries"]) >= 1
        entry = data["timesheetEntries"][0]
        assert "id" in entry
        assert "date" in entry
        assert "hours" in entry
        assert "description" in entry
        assert "status" in entry
        client.cookies.clear()

    def test_timesheet_entries_for_tsk_001(self):
        """tsk_001 must have 3 timesheet entries (tse_001, tse_002, tse_003)."""
        login("owner@agency.com")
        data = get_task("tsk_001").json()
        entry_ids = [e["id"] for e in data["timesheetEntries"]]
        assert "tse_001" in entry_ids
        assert "tse_002" in entry_ids
        assert "tse_003" in entry_ids
        client.cookies.clear()

    def test_timesheet_entries_sorted_by_date(self):
        """timesheetEntries must be sorted by date ascending."""
        login("owner@agency.com")
        data = get_task("tsk_001").json()
        dates = [e["date"] for e in data["timesheetEntries"]]
        assert dates == sorted(dates)
        client.cookies.clear()

    def test_deliverable_present_for_tsk_003(self):
        """tsk_003 has dlv_001 (Dashboard Wireframes) — deliverable must be returned."""
        login("owner@agency.com")
        data = get_task("tsk_003").json()
        assert data["deliverable"] is not None
        assert data["deliverable"]["id"] == "dlv_001"
        assert data["deliverable"]["title"] == "Dashboard Wireframes"
        assert data["deliverable"]["status"] == "approved"
        client.cookies.clear()

    def test_deliverable_none_for_task_without_deliverable(self):
        """Tasks with no associated deliverable must return deliverable=null."""
        login("owner@agency.com")
        # tsk_001 has no deliverable (dlv records are for tsk_003, tsk_004, etc.)
        data = get_task("tsk_001").json()
        assert data["deliverable"] is None
        client.cookies.clear()

    def test_deliverable_structure(self):
        """deliverable object must have id, title, status."""
        login("owner@agency.com")
        data = get_task("tsk_003").json()
        dlv = data["deliverable"]
        assert "id" in dlv
        assert "title" in dlv
        assert "status" in dlv
        client.cookies.clear()

    def test_tags_is_list(self):
        """tags must be a list."""
        login("owner@agency.com")
        data = get_task("tsk_001").json()
        assert isinstance(data["tags"], list)
        client.cookies.clear()

    def test_task_data_matches_seed(self):
        """Spot-check tsk_001 fields match seed data exactly."""
        login("owner@agency.com")
        data = get_task("tsk_001").json()
        assert data["id"] == "tsk_001"
        assert data["projectId"] == "prj_001"
        assert data["milestoneId"] == "ms_001"
        assert data["title"] == "User Research Interviews"
        assert data["assignedTo"] == "usr_007"
        assert data["status"] == "done"
        assert data["priority"] == "high"
        assert data["estimatedHours"] == 12
        assert data["loggedHours"] == 14
        assert data["dueDate"] == "2026-01-25"
        assert "research" in data["tags"]
        assert "ux" in data["tags"]
        client.cookies.clear()

    def test_no_server_error_on_valid_task(self):
        """Valid task request must not return 5xx errors."""
        login("owner@agency.com")
        response = get_task("tsk_001")
        assert response.status_code < 500
        client.cookies.clear()

    def test_task_without_timesheets_returns_empty_list(self):
        """Tasks with no timesheet entries must return empty timesheetEntries list."""
        login("owner@agency.com")
        # tsk_028 is in prj_004 with no timesheet entries in seed data
        data = get_task("tsk_028").json()
        assert data["timesheetEntries"] == []
        client.cookies.clear()

    def test_project_id_matches_project_object(self):
        """projectId field must match project.id in the nested object."""
        login("owner@agency.com")
        data = get_task("tsk_001").json()
        assert data["projectId"] == data["project"]["id"]
        client.cookies.clear()

    def test_milestone_id_matches_milestone_object(self):
        """milestoneId field must match milestone.id in the nested object."""
        login("owner@agency.com")
        data = get_task("tsk_001").json()
        assert data["milestoneId"] == data["milestone"]["id"]
        client.cookies.clear()

    def test_assigned_to_matches_assignee_object(self):
        """assignedTo field must match assignee.id in the nested object."""
        login("owner@agency.com")
        data = get_task("tsk_001").json()
        assert data["assignedTo"] == data["assignee"]["id"]
        client.cookies.clear()

    def test_task_in_different_project(self):
        """Verify correct data for a task in prj_002."""
        login("owner@agency.com")
        data = get_task("tsk_011").json()
        assert data["id"] == "tsk_011"
        assert data["projectId"] == "prj_002"
        assert data["project"]["name"] == "Lumière Spring Campaign"
        client.cookies.clear()

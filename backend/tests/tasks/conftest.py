"""
Shared pytest fixtures for task tests.

The task create/delete tests write real rows to the database.
This conftest adds an autouse fixture that removes test-created tasks
after every test so the database stays clean between runs.
"""

import pytest
from sqlalchemy import text

from app.db.database import SessionLocal

# Titles used exclusively by the test suite — never present in seed data.
_TEST_TITLES = (
    "Test Task Creation",
    "Minimal Task",
    "PM2 Test Task",
    "Deletable Task",
    "PM2 Deletable Task",
)


@pytest.fixture(autouse=True)
def cleanup_test_tasks():
    """
    Delete test-created tasks after every test.

    Runs after the test body (yield). Only removes tasks whose titles
    match the known test-only values and that have no timesheet entries
    (matching the delete-endpoint guard so we never orphan ledger rows).
    """
    yield

    with SessionLocal() as db:
        db.execute(
            text("""
                DELETE FROM tasks
                WHERE title = ANY(:titles)
                AND id NOT IN (
                    SELECT DISTINCT task_id FROM timesheet_entries
                )
            """),
            {"titles": list(_TEST_TITLES)},
        )
        db.commit()

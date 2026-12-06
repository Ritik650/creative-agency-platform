"""Baseline schema from the course project (formerly backend/init.sql).

Revision ID: 0001
Revises:
Create Date: 2026-12-06

A database created by the old init.sql already matches this revision:
mark it with `alembic stamp 0001` instead of upgrading.
"""

from pathlib import Path

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

SQL_FILE = Path(__file__).resolve().parent.parent / "sql" / "0001_baseline.sql"

TABLES = [
    "activity_log", "notifications", "comments", "deliverable_versions", "deliverables",
    "brief_attachments", "brief_versions", "briefs", "expenses", "budget_line_items",
    "budget_requests", "timesheet_entries", "tasks", "milestones", "project_team_members",
    "projects", "clients", "users", "schema_version",
]


def upgrade() -> None:
    # exec_driver_sql runs the file as-is (no ':name' bind parsing), many statements at once.
    op.get_bind().exec_driver_sql(SQL_FILE.read_text())


def downgrade() -> None:
    for table in TABLES:
        op.execute(f"DROP TABLE IF EXISTS {table} CASCADE")
    op.execute("DROP FUNCTION IF EXISTS update_updated_at_column() CASCADE")

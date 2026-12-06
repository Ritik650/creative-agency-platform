"""
Pytest configuration and fixtures for database transaction rollback.

This module provides fixtures that ensure database state is rolled back
after each test, preventing test pollution.
"""

import os
from typing import Generator

# Test settings must be in place before the app (and its settings) are imported.
os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("BCRYPT_ROUNDS", "4")  # fast hashing for 1,000+ logins
os.environ.setdefault("LOGIN_RATE_LIMIT_PER_MINUTE", "0")  # limiter tested on its own
os.environ.setdefault("LLM_PROVIDER", "fake")  # never call a real LLM in tests
os.environ.setdefault("CRON_SECRET", "test-cron-secret")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db.database import SessionLocal, engine
from app.db.seed import (
    BUDGET_LINE_ITEMS_DATA,
    BUDGET_REQUESTS_DATA,
    EXPENSES_DATA,
    parse_date,
    parse_datetime,
)
from app.main import app


@pytest.fixture(scope="session", autouse=True)
def seeded_database() -> None:
    """
    Seed the demo data once per test run.

    Previously the data only appeared when a test happened to start the app's
    lifespan first, so tests that used a module-level TestClient failed on a
    fresh database. Seeding here makes the suite independent of test order.
    The schema itself comes from `alembic upgrade head`.
    """
    from app.db.seed import seed_database

    with SessionLocal() as session:
        seed_database(session)


@pytest.fixture(scope="function")
def db_session() -> Generator[Session, None, None]:
    """
    Create a database session with transaction rollback after each test.

    This fixture:
    1. Creates a new session
    2. Begins a transaction
    3. Yields the session for test use
    4. Rolls back the transaction after the test

    Yields:
        Session: A SQLAlchemy session with automatic rollback.
    """
    connection = engine.connect()
    transaction = connection.begin()
    session = SessionLocal(bind=connection)

    yield session

    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture(scope="function")
def client(db_session: Session) -> Generator[TestClient, None, None]:
    """
    Create a TestClient with database session override.

    This fixture overrides the get_db dependency to use the
    test session with automatic rollback.

    Args:
        db_session: The test database session.

    Yields:
        TestClient: A FastAPI test client with transaction rollback.
    """
    from app.db.dependencies import get_db

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


@pytest.fixture(scope="function")
def reset_budgets(db_session: Session) -> None:
    """
    Reset budget-related tables to seed data state.

    This fixture truncates and re-seeds budget_requests, budget_line_items,
    and expenses tables to ensure consistent test state.
    """
    db_session.execute(text("DELETE FROM budget_line_items"))
    db_session.execute(text("DELETE FROM budget_requests"))
    db_session.execute(text("DELETE FROM expenses"))
    db_session.commit()

    for budget in BUDGET_REQUESTS_DATA:
        db_session.execute(
            text("""
            INSERT INTO budget_requests (
                id, project_id, title, description, requested_by, status,
                total_amount, submitted_at, agency_approved_by, agency_approved_at,
                agency_rejection_notes, client_approved_by, client_approved_at,
                client_approval_notes, notes
            ) VALUES (
                :id, :project_id, :title, :description, :requested_by, :status,
                :total_amount, :submitted_at, :agency_approved_by, :agency_approved_at,
                :agency_rejection_notes, :client_approved_by, :client_approved_at,
                :client_approval_notes, :notes
            )
            """),
            {
                "id": budget[0],
                "project_id": budget[1],
                "title": budget[2],
                "description": budget[3],
                "requested_by": budget[4],
                "status": budget[5],
                "total_amount": budget[6],
                "submitted_at": parse_datetime(budget[7]),
                "agency_approved_by": budget[8],
                "agency_approved_at": parse_datetime(budget[9]) if budget[9] else None,
                "agency_rejection_notes": budget[10],
                "client_approved_by": budget[11],
                "client_approved_at": parse_datetime(budget[12])
                if budget[12]
                else None,
                "client_approval_notes": budget[13],
                "notes": budget[14],
            },
        )

    for item in BUDGET_LINE_ITEMS_DATA:
        db_session.execute(
            text("""
            INSERT INTO budget_line_items (id, budget_id, description, category, quantity, unit_cost, total)
            VALUES (:id, :budget_id, :description, :category, :quantity, :unit_cost, :total)
            """),
            {
                "id": item[0],
                "budget_id": item[1],
                "description": item[2],
                "category": item[3],
                "quantity": item[4],
                "unit_cost": item[5],
                "total": item[6],
            },
        )

    for expense in EXPENSES_DATA:
        db_session.execute(
            text("""
            INSERT INTO expenses (id, project_id, title, category, amount, date, recorded_by, status, notes)
            VALUES (:id, :project_id, :title, :category, :amount, :date, :recorded_by, :status, :notes)
            """),
            {
                "id": expense[0],
                "project_id": expense[1],
                "title": expense[2],
                "category": expense[3],
                "amount": expense[4],
                "date": parse_date(expense[5]),
                "recorded_by": expense[6],
                "status": expense[7],
                "notes": expense[8] if len(expense) > 8 else None,
            },
        )

    db_session.commit()

"""
Database connection manager with synchronous connection pooling.

This module provides:
- Synchronous engine with connection pooling
- Synchronous session factory
- Connection lifecycle management
- Graceful error handling
"""

import logging
from typing import Generator

from sqlalchemy import Engine, text
from sqlalchemy import create_engine as sqlalchemy_create_engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.db.config import settings

logger = logging.getLogger(__name__)


def create_engine() -> Engine:
    """
    Create a synchronous SQLAlchemy engine with connection pooling.
    
    Returns:
        Engine: The configured engine instance.
    """
    return sqlalchemy_create_engine(
        settings.DATABASE_URL,
        pool_size=settings.DATABASE_POOL_SIZE,
        max_overflow=settings.DATABASE_MAX_OVERFLOW,
        pool_timeout=settings.DATABASE_POOL_TIMEOUT,
        pool_recycle=settings.DATABASE_POOL_RECYCLE,
        pool_pre_ping=True,  # Enable connection health checks
        echo=False,  # Set to True for SQL query logging
    )


def create_session_factory(engine: Engine) -> sessionmaker[Session]:
    """
    Create a synchronous session factory.
    
    Args:
        engine: The engine to bind the session factory to.
        
    Returns:
        sessionmaker: The session factory for creating sessions.
    """
    return sessionmaker(
        bind=engine,
        expire_on_commit=False,
        autocommit=False,
        autoflush=False,
    )


# Global engine and session factory instances
engine: Engine = create_engine()
SessionLocal: sessionmaker[Session] = create_session_factory(engine)


def check_database_connection() -> bool:
    """
    Check if the database connection is healthy.
    
    Returns:
        bool: True if connection is successful, False otherwise.
    """
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        logger.debug("Database connection established successfully")  # runs on every /health check
        return True
    except SQLAlchemyError as e:
        logger.error(f"Failed to connect to database: {e}")
        return False


def get_session() -> Generator[Session, None, None]:
    """
    Dependency that provides a synchronous database session.
    
    Yields:
        Session: A synchronous database session.
        
    Raises:
        SQLAlchemyError: If there's a database error.
    """
    with SessionLocal() as session:
        try:
            yield session
        except SQLAlchemyError as e:
            logger.error(f"Database session error: {e}")
            session.rollback()
            raise
        finally:
            session.close()


def close_database_connection() -> None:
    """
    Close the database connection pool gracefully.
    
    This should be called during application shutdown.
    """
    try:
        engine.dispose()
        logger.info("Database connection pool disposed successfully")
    except SQLAlchemyError as e:
        logger.error(f"Error closing database connection: {e}")
        raise


def init_database() -> None:
    """
    Initialize database connection.
    
    This should be called during application startup.
    Verifies the connection is working.
    """
    if not check_database_connection():
        raise RuntimeError("Failed to establish database connection")

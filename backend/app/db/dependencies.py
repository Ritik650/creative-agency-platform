"""
FastAPI dependencies for database sessions.

This module provides dependency injection functions for database sessions
that can be used in FastAPI route handlers.
"""

from typing import Generator

from fastapi import Depends, HTTPException, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.db.database import get_session


def get_db() -> Generator[Session, None, None]:
    """
    FastAPI dependency that provides a synchronous database session.
    
    This dependency handles:
    - Session creation
    - Automatic rollback on errors
    - Session cleanup
    
    Yields:
        Session: A synchronous database session.
    """
    for session in get_session():
        try:
            yield session
        except SQLAlchemyError as e:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Database service unavailable",
            ) from e


def get_db_or_503() -> Session:
    """
    FastAPI dependency that provides a database session or raises 503.
    
    Use this when you need a guaranteed database connection and want
    to return a 503 Service Unavailable if the database is not accessible.
    
    Returns:
        Session: A synchronous database session.
        
    Raises:
        HTTPException: 503 if database is unavailable.
    """
    try:
        for session in get_session():
            return session
    except SQLAlchemyError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service unavailable",
        ) from e

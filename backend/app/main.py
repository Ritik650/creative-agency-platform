"""
FastAPI application factory.

This module creates and configures the main FastAPI application with:
- Database connection lifecycle management
- API routers
- Exception handlers
- Health check endpoint
"""

import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, HTTPException, Request
from fastapi.exception_handlers import http_exception_handler
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.api import api_router
from app.db.config import settings
from app.db.database import SessionLocal, check_database_connection, close_database_connection
from app.db.seed import seed_database
from app.jobs.worker import InProcessWorker

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)

logger = logging.getLogger(__name__)


class HealthResponse(BaseModel):
    """Response model for health check endpoint."""
    
    status: str
    database: str


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Application lifespan context manager.
    
    Handles startup and shutdown events:
    - Startup: Verify database connection
    - Shutdown: Close database connection pool
    
    Args:
        app: The FastAPI application instance.
        
    Yields:
        None
    """
    # Startup
    logger.info("Starting up application...")
    
    # Check database connection
    if check_database_connection():
        logger.info("Database connection verified")
        
        # Seed demo data if tables are empty
        if settings.SEED_ON_STARTUP:
            with SessionLocal() as session:
                seed_database(session)
    else:
        logger.warning("Database connection failed - some features may not work")

    # On hosts without a separate worker service (e.g. a free web instance),
    # the job worker can run as a background thread inside the API process.
    worker = InProcessWorker() if settings.RUN_WORKER_IN_PROCESS else None
    if worker:
        worker.start()

    yield

    # Shutdown
    logger.info("Shutting down application...")
    if worker:
        worker.stop()
    close_database_connection()
    logger.info("Application shutdown complete")


def create_app() -> FastAPI:
    """
    Create and configure the FastAPI application.
    
    Returns:
        FastAPI: The configured FastAPI application instance.
    """
    app = FastAPI(
        title="Creative Marketing Agency API",
        description="""
        Backend API for the Creative Marketing Agency Platform.
        
        This API provides endpoints for managing:
        - Projects and milestones
        - Tasks and timesheets
        - Budgets and expenses
        - Briefs and deliverables
        - Users and clients
        - Notifications and activity logs
        """,
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )
    
    # Add CORS middleware
    # Configure for frontend origin to allow credentials (cookies)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,  # from CORS_ORIGINS
        allow_credentials=True,  # Required for cookies
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization", "X-Cron-Secret"],
    )

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        if settings.is_production:
            response.headers.setdefault(
                "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
            )
        return response
    
    # Include API routers
    app.include_router(api_router)
    
    # Health check endpoint
    @app.get(
        "/health",
        response_model=HealthResponse,
        tags=["health"],
        summary="Health check",
        description="Check the health status of the API and its dependencies.",
    )
    def health_check() -> HealthResponse:
        """
        Health check endpoint.
        
        Returns the health status of the API and database connection.
        
        Returns:
            HealthResponse: Health status information.
        """
        db_status = "connected" if check_database_connection() else "disconnected"
        return HealthResponse(
            status="healthy",
            database=db_status,
        )
    
    # Root endpoint
    @app.get(
        "/",
        tags=["root"],
        summary="API root",
        description="Returns basic information about the API.",
    )
    async def root() -> dict:
        """
        Root endpoint.
        
        Returns basic API information and links to documentation.
        
        Returns:
            dict: API information.
        """
        return {
            "name": "Creative Marketing Agency API",
            "version": "0.1.0",
            "docs": "/docs",
            "redoc": "/redoc",
        }
    
    # Custom exception handler for HTTP exceptions
    @app.exception_handler(HTTPException)
    async def custom_http_exception_handler(request, exc):
        """
        Custom HTTP exception handler.
        
        Logs the exception and returns the standard HTTP exception response.
        """
        logger.error(f"HTTP exception: {exc.status_code} - {exc.detail}")
        return await http_exception_handler(request, exc)
    
    return app


# Create the application instance
app = create_app()

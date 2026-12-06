"""
Entry point for the Creative Marketing Agency Platform Backend.

This module provides the main entry point for running the FastAPI application
using uvicorn as the ASGI server.

Usage:
    python main.py
    
Environment Variables:
    The application uses environment variables for configuration.
    Copy .env.example to .env and configure as needed.
"""

import uvicorn

from app.main import app


def main() -> None:
    """
    Run the FastAPI application using uvicorn.
    
    This function starts the uvicorn ASGI server with the FastAPI application.
    Configuration can be modified here or via environment variables.
    """
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,  # Enable auto-reload for development
        log_level="info",
    )


if __name__ == "__main__":
    main()

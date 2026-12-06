"""
Database configuration using pydantic-settings for type-safe environment variables.
"""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# Get the backend directory path (3 levels up from this file)
BACKEND_DIR = Path(__file__).parent.parent.parent


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.
    
    Environment variables can be set via:
    - .env file in the backend directory
    - System environment variables
    """
    
    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )
    
    # Database configuration
    DATABASE_HOST: str = "localhost"
    DATABASE_PORT: int = 5433
    DATABASE_NAME: str = "app_db"
    DATABASE_USER: str = "app_admin"
    DATABASE_PASSWORD: str = "S3cur3P!ssw0rd!2024"
    
    # Connection pool settings
    DATABASE_POOL_SIZE: int = 5
    DATABASE_MAX_OVERFLOW: int = 10
    DATABASE_POOL_TIMEOUT: int = 30
    DATABASE_POOL_RECYCLE: int = 3600
    
    @property
    def DATABASE_URL(self) -> str:
        """
        Construct the synchronous PostgreSQL connection URL.
        
        Returns:
            str: The psycopg2 connection URL for SQLAlchemy.
        """
        return (
            f"postgresql://{self.DATABASE_USER}:{self.DATABASE_PASSWORD}"
            f"@{self.DATABASE_HOST}:{self.DATABASE_PORT}/{self.DATABASE_NAME}"
        )
    
    @property
    def DATABASE_URL_SYNC(self) -> str:
        """
        Construct the sync PostgreSQL connection URL (for migrations, admin tasks).
        
        Returns:
            str: The psycopg2 connection URL.
        """
        return (
            f"postgresql://{self.DATABASE_USER}:{self.DATABASE_PASSWORD}"
            f"@{self.DATABASE_HOST}:{self.DATABASE_PORT}/{self.DATABASE_NAME}"
        )


@lru_cache
def get_settings() -> Settings:
    """
    Get cached settings instance.
    
    Uses lru_cache to ensure settings are only loaded once.
    
    Returns:
        Settings: The application settings instance.
    """
    return Settings()


# Global settings instance
settings = get_settings()

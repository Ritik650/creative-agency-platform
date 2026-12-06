"""
Database configuration using pydantic-settings for type-safe environment variables.
"""

from functools import lru_cache
from pathlib import Path
from urllib.parse import quote_plus

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Used only for local development; production refuses to start with it.
DEV_JWT_SECRET = "dev-secret-key-change-me"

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
    
    # Full connection URL (e.g. from Neon or Render). When set, it wins over
    # the DATABASE_HOST/PORT/NAME/USER/PASSWORD parts above.
    DATABASE_URL_ENV: str | None = Field(default=None, validation_alias="DATABASE_URL")

    # Connection pool settings
    DATABASE_POOL_SIZE: int = 5
    DATABASE_MAX_OVERFLOW: int = 10
    DATABASE_POOL_TIMEOUT: int = 30
    DATABASE_POOL_RECYCLE: int = 3600

    # Application environment: development | test | production
    APP_ENV: str = "development"

    # Auth
    JWT_SECRET_KEY: str = DEV_JWT_SECRET
    BCRYPT_ROUNDS: int = 12
    COOKIE_SECURE: bool | None = None  # defaults to True in production
    LOGIN_RATE_LIMIT_PER_MINUTE: int = 10

    # Comma-separated list of browser origins allowed by CORS
    CORS_ORIGINS: str = "http://localhost:3000"

    # Seed demo data on startup when the users table is empty
    SEED_ON_STARTUP: bool = True

    # LLM (AI brief assistant): gemini | openai | anthropic | groq | fake | none
    LLM_PROVIDER: str = "none"
    LLM_MODEL: str | None = None
    # Tried once when the main model is overloaded, rate limited or times out
    LLM_FALLBACK_MODEL: str | None = None
    LLM_TIMEOUT_SECONDS: float = 45.0
    GEMINI_API_KEY: str | None = None
    OPENAI_API_KEY: str | None = None
    ANTHROPIC_API_KEY: str | None = None
    GROQ_API_KEY: str | None = None
    AI_DAILY_LIMIT_PER_USER: int = 30

    # Background jobs
    CRON_SECRET: str | None = None
    RUN_WORKER_IN_PROCESS: bool = False
    WORKER_POLL_SECONDS: float = 5.0

    @property
    def is_production(self) -> bool:
        return self.APP_ENV.lower() == "production"

    @property
    def cookie_secure(self) -> bool:
        if self.COOKIE_SECURE is not None:
            return self.COOKIE_SECURE
        return self.is_production

    @property
    def cors_origins(self) -> list[str]:
        return [o.strip().rstrip("/") for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @model_validator(mode="after")
    def _check_production_secrets(self) -> "Settings":
        if self.is_production and self.JWT_SECRET_KEY == DEV_JWT_SECRET:
            raise ValueError("JWT_SECRET_KEY must be set to a strong secret when APP_ENV=production")
        if self.is_production and len(self.JWT_SECRET_KEY) < 32:
            raise ValueError("JWT_SECRET_KEY must be at least 32 characters in production")
        return self
    
    @property
    def DATABASE_URL(self) -> str:
        """
        Construct the synchronous PostgreSQL connection URL.
        
        Returns:
            str: The psycopg2 connection URL for SQLAlchemy.
        """
        if self.DATABASE_URL_ENV:
            return normalize_database_url(self.DATABASE_URL_ENV)
        return (
            f"postgresql://{self.DATABASE_USER}:{quote_plus(self.DATABASE_PASSWORD)}"
            f"@{self.DATABASE_HOST}:{self.DATABASE_PORT}/{self.DATABASE_NAME}"
        )
    
    @property
    def DATABASE_URL_SYNC(self) -> str:
        """
        Construct the sync PostgreSQL connection URL (for migrations, admin tasks).
        
        Returns:
            str: The psycopg2 connection URL.
        """
        return self.DATABASE_URL


def normalize_database_url(url: str) -> str:
    """Make provider URLs usable by SQLAlchemy + psycopg2 (postgres:// -> postgresql://)."""
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    if url.startswith("postgresql+asyncpg://"):
        url = "postgresql://" + url[len("postgresql+asyncpg://"):]
    return url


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

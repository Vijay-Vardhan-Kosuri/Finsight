"""Application configuration using Pydantic Settings."""

from functools import lru_cache
from typing import List
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central configuration loaded from environment variables or .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    APP_NAME: str = "FinSight"
    APP_VERSION: str = "1.0.0"
    APP_ENV: str = "development"
    DEBUG: bool = True

    SECRET_KEY: str = Field(
        default="finsight-dev-secret-key-change-in-production-32chars-minimum"
    )
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Default to SQLite for zero-friction local dev; override with PostgreSQL in .env / Docker
    DATABASE_URL: str = "sqlite:///./finsight.db"

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"
    RATE_LIMIT_PER_MINUTE: int = 240
    MAX_UPLOAD_SIZE_MB: int = 10
    UPLOAD_DIR: str = "./uploads"
    EXPORT_DIR: str = "./exports"

    BOOTSTRAP_ADMIN_EMAIL: str = "admin@finsight.com"
    BOOTSTRAP_ADMIN_PASSWORD: str = "Admin@FinSight123!"
    BOOTSTRAP_ADMIN_NAME: str = "FinSight Super Admin"

    DEFAULT_CURRENCY: str = "USD"
    SUPPORTED_CURRENCIES: str = "USD,EUR,GBP,INR,CAD,AUD,JPY"

    @property
    def cors_origins_list(self) -> List[str]:
        """Return parsed list of allowed CORS origins."""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def supported_currencies_list(self) -> List[str]:
        """Return parsed list of supported ISO 4217 currency codes."""
        return [c.strip().upper() for c in self.SUPPORTED_CURRENCIES.split(",") if c.strip()]

    @property
    def is_sqlite(self) -> bool:
        """Whether the configured database backend is SQLite."""
        return self.DATABASE_URL.startswith("sqlite")


@lru_cache()
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()

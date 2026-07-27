from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
    )

    SERVICE_NAME: str = "auth-service"
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"
    DEBUG: bool = False

    HOST: str = "0.0.0.0"
    PORT: int = 8001
    ALLOWED_ORIGINS: list[str] = [
        "http://localhost:3000",
        "https://*.up.railway.app",
        "https://kazana.app",
    ]
    ALLOWED_HOSTS: list[str] = ["*"]

    DATABASE_URL: str = "postgresql+asyncpg://kazana:kazana@localhost:5432/kazana_auth"
    DATABASE_POOL_SIZE: int = 10
    DATABASE_MAX_OVERFLOW: int = 20

    REDIS_URL: str = "redis://localhost:6379/0"

    JWT_SECRET_KEY: str = "change-me-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    JWT_REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    JWT_ISSUER: str = "kazana"

    OAUTH_GOOGLE_CLIENT_ID: str = ""
    OAUTH_GOOGLE_CLIENT_SECRET: str = ""
    OAUTH_LINKEDIN_CLIENT_ID: str = ""
    OAUTH_LINKEDIN_CLIENT_SECRET: str = ""
    OAUTH_GITHUB_CLIENT_ID: str = ""
    OAUTH_GITHUB_CLIENT_SECRET: str = ""

    ENCRYPTION_KEY: str = "change-me-in-production"


@lru_cache
def get_settings() -> Settings:
    return Settings()

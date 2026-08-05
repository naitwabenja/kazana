from __future__ import annotations

from functools import lru_cache
from typing import Any

from pydantic_settings import BaseSettings, SettingsConfigDict

# Production must not run with these placeholder values.
_FORBIDDEN_DEFAULTS = {
    "change-me-in-production",
    "dev-secret-key-change-in-production",
    "change-me",
}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    SERVICE_NAME: str = "auth-service"
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"
    DEBUG: bool = False

    HOST: str = "0.0.0.0"
    PORT: int = 8001
    ALLOWED_ORIGINS: list[str] = [
        "http://localhost:3000",
        "https://kazana.app",
        "https://*.up.railway.app",
    ]
    ALLOWED_ORIGINS_REGEX: list[str] = []
    ALLOWED_HOSTS: list[str] = ["localhost", "127.0.0.1"]

    DATABASE_URL: str = "postgresql+asyncpg://kazana:kazana@localhost:5432/kazana_auth"
    DATABASE_POOL_SIZE: int = 10
    DATABASE_MAX_OVERFLOW: int = 20
    DATABASE_POOL_PRE_PING: bool = True

    REDIS_URL: str = "redis://localhost:6379/0"
    # Set to true in production where Redis is always available.
    USE_REDIS_RATE_LIMIT: bool = False

    # JWT (asymmetric RS256 preferred in production).
    JWT_ALGORITHM: str = "HS256"
    JWT_SECRET_KEY: str = "change-me-in-production"
    JWT_PRIVATE_KEY_PATH: str = ""
    JWT_PUBLIC_KEY_PATH: str = ""
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    JWT_REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    JWT_ISSUER: str = "kazana"
    JWT_AUDIENCE: str = "kazana-api"

    # Rate limiting (per-IP) for authentication endpoints.
    RATE_LIMIT_LOGIN_REQUESTS: int = 10
    RATE_LIMIT_LOGIN_WINDOW_SECONDS: int = 60
    RATE_LIMIT_REGISTER_REQUESTS: int = 5
    RATE_LIMIT_REGISTER_WINDOW_SECONDS: int = 3600
    RATE_LIMIT_OAUTH_REQUESTS: int = 10
    RATE_LIMIT_OAUTH_WINDOW_SECONDS: int = 60
    RATE_LIMIT_RESET_REQUESTS: int = 3
    RATE_LIMIT_RESET_WINDOW_SECONDS: int = 3600

    # Account lockout.
    MAX_FAILED_LOGIN_ATTEMPTS: int = 5
    ACCOUNT_LOCKOUT_MINUTES: int = 15

    # Password policy.
    PASSWORD_MIN_LENGTH: int = 12
    BREACH_CHECK_ENABLED: bool = False

    # Email verification.
    EMAIL_VERIFICATION_REQUIRED: bool = False
    EMAIL_VERIFICATION_TOKEN_EXPIRE_HOURS: int = 24

    # MFA.
    MFA_ENABLED: bool = False

    # Security headers.
    CSP_ALLOWED_ORIGINS: list[str] = []

    OAUTH_GOOGLE_CLIENT_ID: str = ""
    OAUTH_GOOGLE_CLIENT_SECRET: str = ""
    OAUTH_LINKEDIN_CLIENT_ID: str = ""
    OAUTH_LINKEDIN_CLIENT_SECRET: str = ""
    OAUTH_GITHUB_CLIENT_ID: str = ""
    OAUTH_GITHUB_CLIENT_SECRET: str = ""

    ENCRYPTION_KEY: str = "change-me-in-production"

    def validate_production(self) -> None:
        if self.ENVIRONMENT != "production":
            return
        if self.JWT_SECRET_KEY in _FORBIDDEN_DEFAULTS or not self.JWT_SECRET_KEY:
            raise RuntimeError(
                "JWT_SECRET_KEY must be set to a strong value in production"
            )
        if self.JWT_ALGORITHM == "HS256" and len(self.JWT_SECRET_KEY) < 32:
            raise RuntimeError(
                "JWT_SECRET_KEY must be at least 32 characters with HS256"
            )
        if "*" in self.ALLOWED_HOSTS:
            raise RuntimeError("ALLOWED_HOSTS must not contain '*' in production")
        if "http://localhost" in self.ALLOWED_ORIGINS:
            raise RuntimeError(
                "ALLOWED_ORIGINS must not include localhost in production"
            )

    @property
    def security_headers(self) -> dict[str, Any]:
        csp = (
            "default-src 'self'; "
            "frame-ancestors 'none'; "
            "base-uri 'self'; "
            "form-action 'self'; "
            "object-src 'none'; "
            "style-src 'self' 'unsafe-inline'; "
            f"img-src 'self' data: {' '.join(self.CSP_ALLOWED_ORIGINS)}; "
            "connect-src 'self'"
        )
        return {"content_security_policy": csp}


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.validate_production()
    return settings

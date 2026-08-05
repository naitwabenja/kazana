from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    SERVICE_NAME: str = "gateway"
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"
    DEBUG: bool = False
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    ALLOWED_ORIGINS: list[str] = [
        "http://localhost:3000",
        "https://kazana.app",
        "https://*.up.railway.app",
    ]
    ALLOWED_ORIGINS_REGEX: list[str] = []
    ALLOWED_HOSTS: list[str] = ["localhost", "127.0.0.1"]

    AUTH_SERVICE_URL: str = "http://auth-service:8001"
    USER_SERVICE_URL: str = "http://user-service:8002"
    ASSESSMENT_SERVICE_URL: str = "http://assessment-service:8003"
    LEARNING_SERVICE_URL: str = "http://learning-service:8004"
    AI_SERVICE_URL: str = "http://ai-service:8005"
    RECOMMENDATION_SERVICE_URL: str = "http://recommendation-service:8006"
    NOTIFICATION_SERVICE_URL: str = "http://notification-service:8007"
    MESSAGING_SERVICE_URL: str = "http://messaging-service:8008"
    PAYMENT_SERVICE_URL: str = "http://payment-service:8009"
    PORTFOLIO_SERVICE_URL: str = "http://portfolio-service:8010"
    ANALYTICS_SERVICE_URL: str = "http://analytics-service:8011"
    RECRUITMENT_SERVICE_URL: str = "http://recruitment-service:8012"
    SEARCH_SERVICE_URL: str = "http://search-service:8013"

    # Public-facing rate limits (per IP).
    RATE_LIMIT_GLOBAL_REQUESTS: int = 120
    RATE_LIMIT_GLOBAL_WINDOW_SECONDS: int = 60
    RATE_LIMIT_AUTH_REQUESTS: int = 20
    RATE_LIMIT_AUTH_WINDOW_SECONDS: int = 60

    # Maximum request body accepted by the gateway (defense against DoS).
    MAX_REQUEST_BYTES: int = 2_000_000

    # When true (production), require a valid Bearer token on all /api routes
    # except the explicit auth allowlist.
    ENFORCE_AUTH: bool = False
    AUTH_SERVICE_TOKEN_URL: str = "http://auth-service:8001/api/v1/auth/me"
    JWT_ALGORITHM: str = "HS256"
    JWT_SECRET_KEY: str = "change-me-in-production"
    JWT_PUBLIC_KEY_PATH: str = ""
    JWT_ISSUER: str = "kazana"
    JWT_AUDIENCE: str = "kazana-api"
    # Path prefixes that may skip authentication when ENFORCE_AUTH is on.
    PUBLIC_PATHS: list[str] = [
        "/health",
        "/metrics",
        "/api/v1/auth/register",
        "/api/v1/auth/login",
        "/api/v1/auth/mfa/login",
        "/api/v1/auth/refresh",
        "/api/v1/auth/oauth",
        "/api/v1/auth/password/reset",
        "/api/v1/auth/email/verify",
    ]

    USE_REDIS_RATE_LIMIT: bool = False
    REDIS_URL: str = "redis://localhost:6379/0"

    def validate_production(self) -> None:
        if self.ENVIRONMENT != "production":
            return
        if "*" in self.ALLOWED_HOSTS:
            raise RuntimeError("ALLOWED_HOSTS must not contain '*' in production")
        if "http://localhost" in self.ALLOWED_ORIGINS:
            raise RuntimeError(
                "ALLOWED_ORIGINS must not include localhost in production"
            )
        if self.ENFORCE_AUTH is False:
            raise RuntimeError("ENFORCE_AUTH must be true in production")


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.validate_production()
    return settings

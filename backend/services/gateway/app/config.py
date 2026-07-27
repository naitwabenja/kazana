from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
    )

    SERVICE_NAME: str = "gateway"
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"
    DEBUG: bool = False
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    ALLOWED_ORIGINS: list[str] = [
        "http://localhost:3000",
        "https://*.up.railway.app",
        "https://kazana.app",
    ]
    ALLOWED_HOSTS: list[str] = ["*"]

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

    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_WINDOW_SECONDS: int = 60


@lru_cache
def get_settings() -> Settings:
    return Settings()

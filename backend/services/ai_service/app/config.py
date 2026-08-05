from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
    )

    SERVICE_NAME: str = "ai-service"
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"
    DEBUG: bool = False
    HOST: str = "0.0.0.0"
    PORT: int = 8005
    ALLOWED_ORIGINS: list[str] = [
        "http://localhost:3000",
        "https://kazana.app",
        "https://*.up.railway.app",
    ]
    ALLOWED_ORIGINS_REGEX: list[str] = []
    ALLOWED_HOSTS: list[str] = ["localhost", "127.0.0.1"]

    # JWT verification (matches auth service signing config).
    JWT_ALGORITHM: str = "HS256"
    JWT_SECRET_KEY: str = "change-me-in-production"
    JWT_PUBLIC_KEY_PATH: str = ""
    JWT_ISSUER: str = "kazana"
    JWT_AUDIENCE: str = "kazana-api"

    DEFAULT_PROVIDER: str = "openai"
    DEFAULT_MODEL: str = "gpt-4-turbo"

    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4-turbo"
    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-small"

    ANTHROPIC_API_KEY: str = ""
    ANTHROPIC_MODEL: str = "claude-3-opus-20240229"

    GOOGLE_API_KEY: str = ""
    GOOGLE_MODEL: str = "gemini-1.5-pro"

    LOCAL_MODEL_PATH: str = ""
    LOCAL_MODEL_NAME: str = ""

    RAG_ENABLED: bool = True
    RAG_TOP_K: int = 5
    RAG_MIN_SCORE: float = 0.7
    EMBEDDING_DIMENSION: int = 1536

    MEMORY_ENABLED: bool = True
    MEMORY_TTL_HOURS: int = 24
    MAX_CONVERSATION_HISTORY: int = 50

    REDIS_URL: str = "redis://localhost:6379/1"

    VECTOR_STORE_TYPE: str = "memory"
    PINECONE_API_KEY: str = ""
    PINECONE_ENVIRONMENT: str = ""
    PINECONE_INDEX: str = "kazana"

    RATE_LIMIT_REQUESTS: int = 50
    RATE_LIMIT_WINDOW_SECONDS: int = 60
    USE_REDIS_RATE_LIMIT: bool = False

    def validate_production(self) -> None:
        if self.ENVIRONMENT != "production":
            return
        if "*" in self.ALLOWED_HOSTS:
            raise RuntimeError("ALLOWED_HOSTS must not contain '*' in production")


@lru_cache
def get_settings() -> Settings:
    return Settings()

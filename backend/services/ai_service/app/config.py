"""AI service configuration."""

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
    ALLOWED_ORIGINS: list[str] = ["http://localhost:3000"]

    # AI Provider
    DEFAULT_PROVIDER: str = "openai"
    DEFAULT_MODEL: str = "gpt-4-turbo"

    # OpenAI
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4-turbo"
    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-small"

    # Anthropic
    ANTHROPIC_API_KEY: str = ""
    ANTHROPIC_MODEL: str = "claude-3-opus-20240229"

    # Google
    GOOGLE_API_KEY: str = ""
    GOOGLE_MODEL: str = "gemini-1.5-pro"

    # Open-source model (local)
    LOCAL_MODEL_PATH: str = ""
    LOCAL_MODEL_NAME: str = ""

    # RAG
    RAG_ENABLED: bool = True
    RAG_TOP_K: int = 5
    RAG_MIN_SCORE: float = 0.7
    EMBEDDING_DIMENSION: int = 1536

    # Memory
    MEMORY_ENABLED: bool = True
    MEMORY_TTL_HOURS: int = 24
    MAX_CONVERSATION_HISTORY: int = 50

    # Redis
    REDIS_URL: str = "redis://localhost:6379/1"

    # Vector store
    VECTOR_STORE_TYPE: str = "memory"
    PINECONE_API_KEY: str = ""
    PINECONE_ENVIRONMENT: str = ""
    PINECONE_INDEX: str = "kazana"

    # Rate limiting
    RATE_LIMIT_REQUESTS: int = 50
    RATE_LIMIT_WINDOW_SECONDS: int = 60


@lru_cache
def get_settings() -> Settings:
    return Settings()
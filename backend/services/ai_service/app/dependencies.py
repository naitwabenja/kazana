"""AI service dependency injection."""

from __future__ import annotations

from typing import Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from kazana_shared.interfaces.ai_provider import (
    AIProvider,
    OpenAIProvider,
    AnthropicProvider,
)
from kazana_shared.security.jwt import TokenConfig, TokenService
from kazana_shared.security.ratelimit import RateLimiter
from kazana_shared.observability.logger import get_logger

from .config import get_settings

_settings = get_settings()
_logger = get_logger("ai-service")

_security_scheme = HTTPBearer(auto_error=False)

_token_config = TokenConfig(
    secret_key=_settings.JWT_SECRET_KEY,
    algorithm=_settings.JWT_ALGORITHM,
    issuer=_settings.JWT_ISSUER,
    audience=_settings.JWT_AUDIENCE,
    private_key_pem=None,
    public_key_pem=None,
)
if _settings.JWT_ALGORITHM == "RS256":
    from pathlib import Path

    if not _settings.JWT_PUBLIC_KEY_PATH:
        raise RuntimeError("RS256 requires JWT_PUBLIC_KEY_PATH")
    _token_config.public_key_pem = Path(_settings.JWT_PUBLIC_KEY_PATH).read_text()

_token_service = TokenService(_token_config)

_redis_client = None
if _settings.USE_REDIS_RATE_LIMIT:
    try:
        import redis.asyncio as aioredis

        _redis_client = aioredis.from_url(
            _settings.REDIS_URL, encoding="utf-8", decode_responses=True
        )
    except Exception:
        _redis_client = None
_rate_limiter = RateLimiter(redis_client=_redis_client)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_security_scheme),
) -> dict:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        payload = _token_service.verify_token(credentials.credentials)
        if not _token_service.is_access_token(credentials.credentials):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token type",
            )
        return payload
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def enforce_rate_limit(request) -> None:
    """Per-user + per-IP rate limit for expensive AI calls."""
    ip = request.client.host if request.client else "unknown"
    user = getattr(request.state, "user_sub", None) or ip
    allowed, retry_after = await _rate_limiter.check(
        "ai",
        f"{user}:{ip}",
        requests=_settings.RATE_LIMIT_REQUESTS,
        window_seconds=_settings.RATE_LIMIT_WINDOW_SECONDS,
    )
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many requests. Please try again later.",
            headers={"Retry-After": str(retry_after or 1)},
        )


def get_rate_limiter() -> RateLimiter:
    return _rate_limiter


_ai_provider: Optional[AIProvider] = None


def get_ai_provider() -> AIProvider:
    """Get or initialize the AI provider based on configuration."""
    global _ai_provider

    if _ai_provider is not None:
        return _ai_provider

    provider_name = _settings.DEFAULT_PROVIDER.lower()

    if provider_name == "openai":
        if not _settings.OPENAI_API_KEY:
            _logger.warning("OPENAI_API_KEY not configured, using mock provider")
            _ai_provider = MockAIProvider()
        else:
            _ai_provider = OpenAIProvider(
                api_key=_settings.OPENAI_API_KEY,
                model=_settings.OPENAI_MODEL,
            )
    elif provider_name == "anthropic":
        if not _settings.ANTHROPIC_API_KEY:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Anthropic API key not configured",
            )
        _ai_provider = AnthropicProvider(
            api_key=_settings.ANTHROPIC_API_KEY,
            model=_settings.ANTHROPIC_MODEL,
        )
    else:
        _ai_provider = MockAIProvider()
        _logger.info(f"Using MockAIProvider (provider={provider_name})")

    _logger.info(
        f"Initialized AI provider: {_ai_provider.get_provider_name()} / {_ai_provider.get_model_name()}"
    )

    return _ai_provider


class MockAIProvider(AIProvider):
    """Mock AI provider for development without API keys."""

    async def complete(self, request):
        return type('Response', (), {
            'content': f"This is a mock response from Kazana AI.\n\n"
                       f"I understand you're looking for career guidance. Since we're in development mode, "
                       f"please configure an AI provider (OpenAI, Anthropic, or Google) to get real AI-powered responses.\n\n"
                       f"System: {request.system_prompt[:100]}...\n"
                       f"Messages: {len(request.messages)}",
            'finish_reason': 'stop',
            'model': 'mock',
            'tool_calls': None,
        })()

    async def complete_stream(self, request):
        yield "Mock streaming response. Configure an AI provider for real responses."

    async def embed(self, request):
        import numpy as np
        return type('Response', (), {
            'embeddings': [np.random.rand(1536).tolist() for _ in request.texts],
            'model': 'mock',
        })()

    def get_model_name(self):
        return "mock-model"

    def get_provider_name(self):
        return "mock"
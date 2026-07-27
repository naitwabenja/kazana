"""AI service dependency injection."""

from __future__ import annotations

from typing import Optional

from fastapi import Depends, HTTPException, status

from kazana_shared.interfaces.ai_provider import (
    AIProvider,
    OpenAIProvider,
    AnthropicProvider,
)
from kazana_shared.observability.logger import get_logger

from .config import get_settings

_settings = get_settings()
_logger = get_logger("ai-service")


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
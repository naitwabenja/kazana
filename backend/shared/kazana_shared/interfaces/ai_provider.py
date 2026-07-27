"""AI provider abstraction layer for multi-model support.

Allows switching between GPT, Claude, Gemini, and open-source models
without changing business logic.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Any, AsyncIterator, Optional


class ModelProvider(str, Enum):
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GOOGLE = "google"
    OPEN_SOURCE = "open_source"
    CUSTOM = "custom"


@dataclass
class AIMessage:
    role: str
    content: str
    name: Optional[str] = None
    tool_calls: list[dict] | None = None


@dataclass
class AICompletionRequest:
    messages: list[AIMessage]
    system_prompt: str = ""
    temperature: float = 0.7
    max_tokens: int = 4096
    stream: bool = False
    tools: list[dict] | None = None


@dataclass
class AICompletionResponse:
    content: str
    finish_reason: str = "stop"
    usage: dict[str, int] | None = None
    model: str = ""
    tool_calls: list[dict] | None = None


@dataclass
class AIEmbeddingRequest:
    texts: list[str]
    model: str = ""


@dataclass
class AIEmbeddingResponse:
    embeddings: list[list[float]]
    model: str = ""
    usage: dict[str, int] | None = None


class AIProvider(ABC):
    """Abstract interface for AI model providers.

    Implementations exist for OpenAI, Anthropic, Google, and local models.
    Business logic depends only on this interface.
    """

    @abstractmethod
    async def complete(
        self, request: AICompletionRequest
    ) -> AICompletionResponse:
        ...

    @abstractmethod
    async def complete_stream(
        self, request: AICompletionRequest
    ) -> AsyncIterator[str]:
        ...

    @abstractmethod
    async def embed(
        self, request: AIEmbeddingRequest
    ) -> AIEmbeddingResponse:
        ...

    @abstractmethod
    def get_model_name(self) -> str:
        ...

    @abstractmethod
    def get_provider_name(self) -> str:
        ...


class OpenAIProvider(AIProvider):
    """OpenAI / Azure OpenAI implementation."""

    def __init__(self, api_key: str, model: str = "gpt-4-turbo"):
        from openai import AsyncOpenAI
        self._client = AsyncOpenAI(api_key=api_key)
        self._model = model

    async def complete(
        self, request: AICompletionRequest
    ) -> AICompletionResponse:
        messages = []
        if request.system_prompt:
            messages.append({"role": "system", "content": request.system_prompt})
        for msg in request.messages:
            messages.append({"role": msg.role, "content": msg.content})
        kwargs = {
            "model": self._model,
            "messages": messages,
            "temperature": request.temperature,
            "max_tokens": request.max_tokens,
        }
        if request.tools:
            kwargs["tools"] = request.tools
        response = await self._client.chat.completions.create(**kwargs)
        choice = response.choices[0]
        return AICompletionResponse(
            content=choice.message.content or "",
            finish_reason=choice.finish_reason or "stop",
            usage=response.usage.model_dump() if response.usage else None,
            model=self._model,
            tool_calls=choice.message.tool_calls,
        )

    async def complete_stream(
        self, request: AICompletionRequest
    ) -> AsyncIterator[str]:
        messages = []
        if request.system_prompt:
            messages.append({"role": "system", "content": request.system_prompt})
        for msg in request.messages:
            messages.append({"role": msg.role, "content": msg.content})
        stream = await self._client.chat.completions.create(
            model=self._model,
            messages=messages,
            temperature=request.temperature,
            max_tokens=request.max_tokens,
            stream=True,
        )
        async for chunk in stream:
            if chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content

    async def embed(
        self, request: AIEmbeddingRequest
    ) -> AIEmbeddingResponse:
        response = await self._client.embeddings.create(
            model="text-embedding-3-small",
            input=request.texts,
        )
        return AIEmbeddingResponse(
            embeddings=[d.embedding for d in response.data],
            model="text-embedding-3-small",
        )

    def get_model_name(self) -> str:
        return self._model

    def get_provider_name(self) -> str:
        return "openai"


class AnthropicProvider(AIProvider):
    """Anthropic Claude implementation."""

    def __init__(self, api_key: str, model: str = "claude-3-opus-20240229"):
        from anthropic import AsyncAnthropic
        self._client = AsyncAnthropic(api_key=api_key)
        self._model = model

    async def complete(
        self, request: AICompletionRequest
    ) -> AICompletionResponse:
        system = request.system_prompt or None
        messages = [
            {"role": m.role, "content": m.content} for m in request.messages
        ]
        response = await self._client.messages.create(
            model=self._model,
            system=system,
            messages=messages,
            temperature=request.temperature,
            max_tokens=request.max_tokens,
        )
        return AICompletionResponse(
            content=response.content[0].text,
            finish_reason="stop",
            model=self._model,
        )

    async def complete_stream(
        self, request: AICompletionRequest
    ) -> AsyncIterator[str]:
        system = request.system_prompt or None
        messages = [
            {"role": m.role, "content": m.content} for m in request.messages
        ]
        async with self._client.messages.create(
            model=self._model,
            system=system,
            messages=messages,
            max_tokens=request.max_tokens,
            stream=True,
        ) as stream:
            async for event in stream:
                if event.type == "content_block_delta":
                    yield event.delta.text

    async def embed(
        self, request: AIEmbeddingRequest
    ) -> AIEmbeddingResponse:
        raise NotImplementedError("Embeddings not available via Anthropic")

    def get_model_name(self) -> str:
        return self._model

    def get_provider_name(self) -> str:
        return "anthropic"
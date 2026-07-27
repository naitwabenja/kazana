"""Caching infrastructure using Redis."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Optional


@dataclass
class CacheConfig:
    host: str = "localhost"
    port: int = 6379
    password: str = ""
    db: int = 0
    default_ttl: int = 3600
    prefix: str = "kazana:"


class CacheService(ABC):
    """Abstract cache service interface."""

    @abstractmethod
    async def get(self, key: str) -> Optional[Any]:
        ...

    @abstractmethod
    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        ...

    @abstractmethod
    async def delete(self, key: str) -> None:
        ...

    @abstractmethod
    async def exists(self, key: str) -> bool:
        ...

    @abstractmethod
    async def clear_pattern(self, pattern: str) -> None:
        ...


class RedisCacheService(CacheService):
    """Redis-based cache implementation."""

    def __init__(self, config: CacheConfig):
        self.config = config
        self._redis: Any = None

    async def connect(self) -> None:
        import redis.asyncio as redis
        self._redis = redis.Redis(
            host=self.config.host,
            port=self.config.port,
            password=self.config.password or None,
            db=self.config.db,
            decode_responses=True,
        )

    async def disconnect(self) -> None:
        if self._redis:
            await self._redis.close()

    def _make_key(self, key: str) -> str:
        return f"{self.config.prefix}{key}"

    async def get(self, key: str) -> Optional[Any]:
        return await self._redis.get(self._make_key(key))

    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        ttl = ttl or self.config.default_ttl
        await self._redis.setex(self._make_key(key), ttl, value)

    async def delete(self, key: str) -> None:
        await self._redis.delete(self._make_key(key))

    async def exists(self, key: str) -> bool:
        return await self._redis.exists(self._make_key(key)) > 0

    async def clear_pattern(self, pattern: str) -> None:
        cursor = 0
        while True:
            cursor, keys = await self._redis.scan(
                cursor, match=self._make_key(pattern)
            )
            if keys:
                await self._redis.delete(*keys)
            if cursor == 0:
                break
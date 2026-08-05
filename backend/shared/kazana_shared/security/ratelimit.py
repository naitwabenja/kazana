"""Rate limiting utilities (Redis-backed with in-memory fallback).

Protects authentication and high-risk endpoints against credential
stuffing, botnets, and DoS. The limiter is a fixed-window counter.

Design:
- Redis-backed when REDIS_URL is available (correct across instances)
- In-memory fallback for single-process dev/test environments
- Returns (allowed: bool, retry_after_seconds: int | None)
- Keys are prefixed and namespaced per service
"""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from typing import Any

from kazana_shared.observability.logger import get_logger

logger = get_logger("rate-limit")


@dataclass
class RateLimitConfig:
    requests: int = 5
    window_seconds: int = 60


@dataclass
class _MemoryCounter:
    window_start: float
    count: int


class InMemoryRateLimiter:
    """Single-process fixed-window rate limiter (dev/test fallback)."""

    def __init__(self) -> None:
        self._counters: dict[str, _MemoryCounter] = {}
        self._lock = asyncio.Lock()

    async def reset(self) -> None:
        async with self._lock:
            self._counters.clear()

    async def check(
        self, key: str, requests: int, window_seconds: int
    ) -> tuple[bool, int | None]:
        now = time.monotonic()
        async with self._lock:
            counter = self._counters.get(key)
            if counter is None or now - counter.window_start >= window_seconds:
                self._counters[key] = _MemoryCounter(now, 1)
                return True, None
            if counter.count >= requests:
                retry = int(
                    window_seconds - (now - counter.window_start)
                )
                return False, max(retry, 1)
            counter.count += 1
            return True, None


class RedisRateLimiter:
    """Redis fixed-window rate limiter (production, multi-instance)."""

    def __init__(self, redis_client: Any) -> None:
        self._redis = redis_client
        self._prefix = "kazana:ratelimit:"

    async def check(
        self, key: str, requests: int, window_seconds: int
    ) -> tuple[bool, int | None]:
        cache_key = f"{self._prefix}{key}"
        try:
            count = await self._redis.incr(cache_key)
            if count == 1:
                await self._redis.expire(cache_key, window_seconds)
            if count > requests:
                ttl = await self._redis.ttl(cache_key)
                retry = int(ttl) if ttl and ttl > 0 else 1
                return False, max(retry, 1)
            return True, None
        except Exception:  # pragma: no cover - redis outage should not 500
            logger.warning("Redis rate limiter unavailable; allowing request")
            return True, None


class RateLimiter:
    """Facade: picks Redis or in-memory backend at runtime."""

    def __init__(self, redis_client: Any | None = None) -> None:
        self._backend: RedisRateLimiter | InMemoryRateLimiter
        if redis_client is not None:
            self._backend = RedisRateLimiter(redis_client)
        else:
            self._backend = InMemoryRateLimiter()

    async def check(
        self,
        scope: str,
        identifier: str,
        requests: int,
        window_seconds: int,
    ) -> tuple[bool, int | None]:
        key = f"{scope}:{identifier}"
        return await self._backend.check(key, requests, window_seconds)

    async def reset(self) -> None:
        if isinstance(self._backend, InMemoryRateLimiter):
            await self._backend.reset()


_default_limiter: RateLimiter | None = None


def get_rate_limiter() -> RateLimiter:
    global _default_limiter
    if _default_limiter is None:
        _default_limiter = RateLimiter()
    return _default_limiter


def set_rate_limiter(limiter: RateLimiter) -> None:
    global _default_limiter
    _default_limiter = limiter

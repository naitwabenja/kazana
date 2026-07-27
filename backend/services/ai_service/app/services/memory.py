"""Conversation memory for the AI Career Coach."""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from typing import Any, Optional

from ..config import get_settings


class ConversationMemory:
    """Manages conversation history for the AI Career Coach.

    Stores conversation history in Redis for persistence across sessions.
    Falls back to in-memory storage when Redis is unavailable.
    """

    def __init__(self):
        self.settings = get_settings()
        self._memory: dict[str, list[dict]] = {}
        self._redis = None
        self._redis_available = False

    async def _ensure_redis(self):
        if self._redis is not None:
            return
        try:
            import redis.asyncio as redis
            self._redis = redis.Redis.from_url(self.settings.REDIS_URL, decode_responses=True)
            await self._redis.ping()
            self._redis_available = True
        except Exception:
            self._redis_available = False

    def create_conversation(self) -> str:
        import uuid
        conversation_id = str(uuid.uuid4())
        if not self._redis_available:
            self._memory[conversation_id] = []
        return conversation_id

    async def add_message(self, conversation_id: str, role: str, content: str) -> None:
        message = {
            "role": role,
            "content": content,
            "timestamp": datetime.utcnow().isoformat(),
        }
        if self._redis_available:
            await self._ensure_redis()
            key = f"conversation:{conversation_id}"
            await self._redis.rpush(key, json.dumps(message))
            await self._redis.expire(key, self.settings.MEMORY_TTL_HOURS * 3600)
        else:
            if conversation_id not in self._memory:
                self._memory[conversation_id] = []
            self._memory[conversation_id].append(message)

    async def get_history(self, conversation_id: str, limit: int = 50) -> list[dict]:
        if self._redis_available:
            await self._ensure_redis()
            key = f"conversation:{conversation_id}"
            raw = await self._redis.lrange(key, -limit, -1)
            return [json.loads(m) for m in raw]
        return self._memory.get(conversation_id, [])[-limit:]

    async def clear(self, conversation_id: str) -> None:
        if self._redis_available:
            await self._ensure_redis()
            await self._redis.delete(f"conversation:{conversation_id}")
        else:
            self._memory.pop(conversation_id, None)
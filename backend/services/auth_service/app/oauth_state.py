"""OAuth state (CSRF) protection.

The OAuth `state` parameter prevents login CSRF: an attacker cannot force a
victim to link an attacker-controlled OAuth account to their session. State
values are single-use, short-lived, and stored server-side before the
authorization redirect so they can be validated on the callback.
"""

from __future__ import annotations

import secrets
import time
from dataclasses import dataclass


@dataclass
class OAuthState:
    value: str
    provider: str
    expires_at: float
    consumed: bool = False


class OAuthStateStore:
    """In-process state store with TTL and single-use semantics.

    For production multi-instance deployments this must be backed by Redis;
    in-memory storage is acceptable for development and single-instance use.
    """

    def __init__(self, ttl_seconds: int = 600) -> None:
        self._states: dict[str, OAuthState] = {}
        self._ttl = ttl_seconds

    def create(self, provider: str) -> str:
        value = secrets.token_urlsafe(32)
        self._states[value] = OAuthState(
            value=value,
            provider=provider,
            expires_at=time.monotonic() + self._ttl,
        )
        self._prune()
        return value

    def consume(self, value: str, provider: str) -> bool:
        """Validate and consume a state value. Returns True if valid."""
        if not value:
            return False
        state = self._states.get(value)
        if not state or state.consumed or state.provider != provider:
            return False
        if time.monotonic() > state.expires_at:
            self._states.pop(value, None)
            return False
        state.consumed = True
        self._states.pop(value, None)
        return True

    def _prune(self) -> None:
        now = time.monotonic()
        expired = [k for k, s in self._states.items() if now > s.expires_at]
        for key in expired:
            self._states.pop(key, None)


_state_store = OAuthStateStore()


def get_oauth_state_store() -> OAuthStateStore:
    return _state_store

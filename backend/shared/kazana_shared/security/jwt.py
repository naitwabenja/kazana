"""JWT token management for authentication and authorization."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Optional

from jose import JWTError, jwt


@dataclass
class TokenConfig:
    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    issuer: str = "kazana"


class TokenService:
    """Service for creating and verifying JWT tokens."""

    def __init__(self, config: TokenConfig):
        self._config = config

    def create_access_token(
        self, subject: str, extra_claims: dict[str, Any] | None = None
    ) -> str:
        now = datetime.utcnow()
        payload = {
            "sub": subject,
            "iat": now,
            "exp": now + timedelta(minutes=self._config.access_token_expire_minutes),
            "iss": self._config.issuer,
            "type": "access",
        }
        if extra_claims:
            payload.update(extra_claims)
        return jwt.encode(payload, self._config.secret_key, algorithm=self._config.algorithm)

    def create_refresh_token(self, subject: str) -> str:
        now = datetime.utcnow()
        payload = {
            "sub": subject,
            "iat": now,
            "exp": now + timedelta(days=self._config.refresh_token_expire_days),
            "iss": self._config.issuer,
            "type": "refresh",
        }
        return jwt.encode(payload, self._config.secret_key, algorithm=self._config.algorithm)

    def verify_token(self, token: str) -> dict[str, Any]:
        try:
            payload = jwt.decode(
                token,
                self._config.secret_key,
                algorithms=[self._config.algorithm],
                issuer=self._config.issuer,
            )
            return payload
        except JWTError:
            raise ValueError("Invalid or expired token")

    def get_subject(self, token: str) -> str:
        payload = self.verify_token(token)
        return payload.get("sub", "")

    def is_access_token(self, token: str) -> bool:
        payload = self.verify_token(token)
        return payload.get("type") == "access"

    def is_refresh_token(self, token: str) -> bool:
        payload = self.verify_token(token)
        return payload.get("type") == "refresh"
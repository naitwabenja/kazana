"""JWT token management for authentication and authorization.

Hardened implementation:
- jti (unique token id) on every token for revocation
- audience claim enforced at verification
- optional asymmetric RSA signing (RS256) for key distribution
- strict algorithm allowlist (no "none" algorithm, no algorithm confusion)
- constant-time comparisons where applicable
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from jose import JWTError, jwt
from jose.constants import ALGORITHMS

SUPPORTED_ALGORITHMS = frozenset({ALGORITHMS.RS256, ALGORITHMS.HS256})


@dataclass
class TokenConfig:
    secret_key: str
    algorithm: str = "RS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    issuer: str = "kazana"
    audience: str = "kazana-api"
    # Asymmetric keys: supply both for RS256.
    private_key_pem: str | None = None
    public_key_pem: str | None = None

    def __post_init__(self) -> None:
        if self.algorithm not in SUPPORTED_ALGORITHMS:
            raise ValueError(
                f"Unsupported JWT algorithm '{self.algorithm}'. "
                f"Allowed: {sorted(SUPPORTED_ALGORITHMS)}"
            )
        if self.algorithm == ALGORITHMS.RS256 and not (
            self.private_key_pem and self.public_key_pem
        ):
            raise ValueError(
                "RS256 requires private_key_pem and public_key_pem"
            )
        if self.algorithm == ALGORITHMS.HS256 and not self.secret_key:
            raise ValueError("HS256 requires a non-empty secret_key")


class TokenService:
    """Service for creating and verifying JWT tokens."""

    def __init__(self, config: TokenConfig):
        self._config = config

    def _signing_key(self) -> Any:
        if self._config.algorithm == ALGORITHMS.RS256:
            return self._config.private_key_pem
        return self._config.secret_key

    def _verification_key(self) -> Any:
        if self._config.algorithm == ALGORITHMS.RS256:
            return self._config.public_key_pem
        return self._config.secret_key

    def _base_payload(self, token_type: str) -> dict[str, Any]:
        now = datetime.now(timezone.utc)
        return {
            "jti": str(uuid.uuid4()),
            "iat": now,
            "nbf": now,
            "iss": self._config.issuer,
            "aud": self._config.audience,
            "type": token_type,
        }

    def create_access_token(
        self, subject: str, extra_claims: dict[str, Any] | None = None
    ) -> str:
        payload = self._base_payload("access")
        payload["sub"] = subject
        payload["exp"] = datetime.now(timezone.utc) + timedelta(
            minutes=self._config.access_token_expire_minutes
        )
        if extra_claims:
            payload.update(extra_claims)
        return jwt.encode(payload, self._signing_key(), algorithm=self._config.algorithm)

    def create_refresh_token(self, subject: str) -> str:
        payload = self._base_payload("refresh")
        payload["sub"] = subject
        payload["exp"] = datetime.now(timezone.utc) + timedelta(
            days=self._config.refresh_token_expire_days
        )
        return jwt.encode(payload, self._signing_key(), algorithm=self._config.algorithm)

    def verify_token(self, token: str) -> dict[str, Any]:
        try:
            payload = jwt.decode(
                token,
                self._verification_key(),
                algorithms=[self._config.algorithm],
                issuer=self._config.issuer,
                audience=self._config.audience,
            )
            # Explicit re-verification of the type claim for defense in depth.
            if payload.get("type") not in ("access", "refresh"):
                raise JWTError("Missing token type claim")
            return payload
        except JWTError:
            raise ValueError("Invalid or expired token")

    def get_jti(self, token: str) -> str:
        return self.verify_token(token).get("jti", "")

    def get_subject(self, token: str) -> str:
        payload = self.verify_token(token)
        return payload.get("sub", "")

    def is_access_token(self, token: str) -> bool:
        try:
            payload = self.verify_token(token)
            return payload.get("type") == "access"
        except ValueError:
            return False

    def is_refresh_token(self, token: str) -> bool:
        try:
            payload = self.verify_token(token)
            return payload.get("type") == "refresh"
        except ValueError:
            return False

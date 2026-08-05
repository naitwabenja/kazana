"""Security middleware shared across Kazana services.

Provides:
- SecurityHeadersMiddleware: hardens HTTP response headers (CSP, HSTS, etc.)
- RequestSizeLimitMiddleware: rejects oversized request bodies (DoS defense)
- RequestIDMiddleware: injects a request id for correlation/tracing
"""

from __future__ import annotations

import uuid
from collections.abc import Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

# Deny-by-default Content Security Policy. Override via allowlist in config.
DEFAULT_SECURITY_HEADERS: dict[str, str] = {
    "X-Frame-Options": "DENY",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": (
        "camera=(), microphone=(), geolocation=(), payment=(), usb=()"
    ),
    "X-XSS-Protection": "0",
    "Cross-Origin-Opener-Policy": "same-origin",
    "Cross-Origin-Resource-Policy": "same-origin",
    "Cross-Origin-Embedder-Policy": "require-corp",
    "Cache-Control": "no-store",
    "Pragma": "no-cache",
}

HSTS_HEADER = "Strict-Transport-Security"


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Add security headers to every response."""

    def __init__(
        self,
        app: Callable,
        *,
        hsts: bool = True,
        hsts_max_age: int = 31536000,
        include_subdomains: bool = True,
        content_security_policy: str | None = None,
        custom_headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(app)
        self._headers = dict(DEFAULT_SECURITY_HEADERS)
        if hsts:
            self._headers[HSTS_HEADER] = (
                f"max-age={hsts_max_age}; includeSubDomains"
                if include_subdomains
                else f"max-age={hsts_max_age}"
            )
        if content_security_policy:
            self._headers["Content-Security-Policy"] = content_security_policy
        if custom_headers:
            self._headers.update(custom_headers)

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        response = await call_next(request)
        for name, value in self._headers.items():
            if name not in response.headers:
                response.headers[name] = value
        return response


class RequestSizeLimitMiddleware(BaseHTTPMiddleware):
    """Reject request bodies larger than the configured limit."""

    def __init__(self, app: Callable, max_bytes: int = 1_000_000) -> None:
        super().__init__(app)
        self._max_bytes = max_bytes

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        length = request.headers.get("content-length")
        if length:
            try:
                if int(length) > self._max_bytes:
                    return JSONResponse(
                        status_code=413,
                        content={"detail": "Request body too large"},
                    )
            except ValueError:
                return JSONResponse(
                    status_code=400,
                    content={"detail": "Invalid Content-Length header"},
                )
        response = await call_next(request)
        return response


class RequestIDMiddleware(BaseHTTPMiddleware):
    """Ensure every request carries a unique, traceable request id."""

    HEADER = "X-Request-ID"

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        request_id = request.headers.get(self.HEADER)
        if not request_id or len(request_id) > 64 or not request_id.isprintable():
            request_id = str(uuid.uuid4())
        request.state.request_id = request_id
        response = await call_next(request)
        response.headers[self.HEADER] = request_id
        return response

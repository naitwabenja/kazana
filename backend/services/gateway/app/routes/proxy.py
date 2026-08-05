"""Proxy router for the API gateway.

Routes incoming requests to the appropriate microservice
based on the URL path prefix.

Security measures:
- Per-IP rate limiting (global + stricter on auth endpoints)
- Hop-by-hop header stripping (request smuggling / cache poisoning defense)
- Forwarded header sanitization (spoofed X-Forwarded-* are ignored)
- Optional authentication enforcement on non-public paths
- Request body size limits
"""

from __future__ import annotations

import asyncio
from typing import Any

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from kazana_shared.security.jwt import TokenConfig, TokenService
from kazana_shared.security.ratelimit import RateLimiter

from ..config import get_settings

router = APIRouter()
settings = get_settings()

_security = HTTPBearer(auto_error=False)

# Hop-by-hop headers that MUST NOT be forwarded between proxy and services.
_HOP_BY_HOP_HEADERS = {
    "connection",
    "keep-alive",
    "proxy-authenticate",
    "proxy-authorization",
    "te",
    "trailer",
    "transfer-encoding",
    "upgrade",
    "host",
    "content-length",
}

# Forwarded headers that the gateway must own (strip client-supplied values).
_FORWARDED_HEADERS = {
    "x-forwarded-for",
    "x-forwarded-host",
    "x-forwarded-proto",
    "x-real-ip",
    "forwarded",
}

SERVICE_ROUTES = {
    "/api/v1/auth": settings.AUTH_SERVICE_URL,
    "/api/v1/users": settings.USER_SERVICE_URL,
    "/api/v1/assessments": settings.ASSESSMENT_SERVICE_URL,
    "/api/v1/learning": settings.LEARNING_SERVICE_URL,
    "/api/v1/ai": settings.AI_SERVICE_URL,
    "/api/v1/recommendations": settings.RECOMMENDATION_SERVICE_URL,
    "/api/v1/notifications": settings.NOTIFICATION_SERVICE_URL,
    "/api/v1/messages": settings.MESSAGING_SERVICE_URL,
    "/api/v1/payments": settings.PAYMENT_SERVICE_URL,
    "/api/v1/portfolio": settings.PORTFOLIO_SERVICE_URL,
    "/api/v1/analytics": settings.ANALYTICS_SERVICE_URL,
    "/api/v1/recruitment": settings.RECRUITMENT_SERVICE_URL,
    "/api/v1/search": settings.SEARCH_SERVICE_URL,
}


def _rate_limiter() -> RateLimiter:
    redis_client = None
    if settings.USE_REDIS_RATE_LIMIT:
        try:
            import redis.asyncio as aioredis

            redis_client = aioredis.from_url(
                settings.REDIS_URL, encoding="utf-8", decode_responses=True
            )
        except Exception:
            redis_client = None
    return RateLimiter(redis_client=redis_client)


_rate_limiter = _rate_limiter()


def _get_service_url(path: str) -> tuple[str, str]:
    """Find the target service URL for the given request path."""
    for prefix, service_url in SERVICE_ROUTES.items():
        if path.startswith(prefix):
            remaining_path = path[len(prefix):] or "/"
            return f"{service_url}{remaining_path}", prefix
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"No service found for path: {path}",
    )


def _is_public_path(path: str) -> bool:
    return any(path.startswith(p) for p in settings.PUBLIC_PATHS)


def _clean_headers(request: Request) -> dict[str, str]:
    """Return a safe header set for the upstream request."""
    headers = {}
    for name, value in request.headers.items():
        lower = name.lower()
        if lower in _HOP_BY_HOP_HEADERS or lower in _FORWARDED_HEADERS:
            continue
        if lower == "cookie":
            # Cookies are not forwarded across services; auth uses tokens.
            continue
        headers[name] = value
    # Set our own forwarding headers from the trusted request scope.
    client_ip = request.client.host if request.client else ""
    if client_ip:
        headers["X-Forwarded-For"] = client_ip
        headers["X-Real-IP"] = client_ip
    headers["X-Forwarded-Proto"] = request.url.scheme
    headers["X-Forwarded-Host"] = request.headers.get("host", "")
    request_id = getattr(request.state, "request_id", None)
    if request_id:
        headers["X-Request-ID"] = request_id
    return headers


async def _enforce_rate_limit(request: Request) -> None:
    ip = request.client.host if request.client else "unknown"
    path = request.url.path
    if path.startswith("/api/v1/auth"):
        allowed, retry_after = await _rate_limiter.check(
            "auth", ip,
            requests=settings.RATE_LIMIT_AUTH_REQUESTS,
            window_seconds=settings.RATE_LIMIT_AUTH_WINDOW_SECONDS,
        )
    else:
        allowed, retry_after = await _rate_limiter.check(
            "global", ip,
            requests=settings.RATE_LIMIT_GLOBAL_REQUESTS,
            window_seconds=settings.RATE_LIMIT_GLOBAL_WINDOW_SECONDS,
        )
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many requests. Please try again later.",
            headers={"Retry-After": str(retry_after or 1)},
        )


async def _verify_token(credentials: HTTPAuthorizationCredentials | None) -> None:
    if not settings.ENFORCE_AUTH:
        return
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        config = TokenConfig(
            secret_key=settings.JWT_SECRET_KEY,
            algorithm=settings.JWT_ALGORITHM,
            issuer=settings.JWT_ISSUER,
            audience=settings.JWT_AUDIENCE,
            public_key_pem=None,
            private_key_pem=None,
        )
        if settings.JWT_ALGORITHM == "RS256":
            from pathlib import Path

            config.public_key_pem = Path(settings.JWT_PUBLIC_KEY_PATH).read_text()
        service = TokenService(config)
        payload = service.verify_token(credentials.credentials)
        if not service.is_access_token(credentials.credentials):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token type",
            )
        _ = payload
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def _proxy_request(request: Request, path: str) -> Response:
    """Forward the request to the target service and return the response."""
    target_url, _ = _get_service_url(path)
    client = request.app.state.http_client

    body = await request.body()
    if len(body) > settings.MAX_REQUEST_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Request body too large",
        )
    headers = _clean_headers(request)

    try:
        response = await client.request(
            method=request.method,
            url=target_url,
            content=body,
            headers=headers,
            params=request.query_params,
        )
        response_headers = {
            name: value
            for name, value in response.headers.items()
            if name.lower() not in _HOP_BY_HOP_HEADERS
        }
        return Response(
            content=response.content,
            status_code=response.status_code,
            headers=response_headers,
        )
    except httpx.RequestError as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Service unavailable",
        )


@router.api_route("/api/v1/{service_path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
async def proxy_all(
    request: Request,
    service_path: str,
    credentials: HTTPAuthorizationCredentials | None = Depends(_security),
) -> Response:
    """Catch-all proxy route for all API requests."""
    await _enforce_rate_limit(request)
    if not _is_public_path(f"/api/v1/{service_path}"):
        await _verify_token(credentials)
    full_path = f"/api/v1/{service_path}"
    return await _proxy_request(request, full_path)


@router.api_route("/health", methods=["GET"])
async def health():
    return {"status": "healthy", "service": "gateway"}

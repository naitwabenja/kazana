"""Kazana Authentication Service - FastAPI application."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware

from kazana_shared.observability.logger import setup_logging, get_logger
from kazana_shared.observability.metrics import get_metrics
from kazana_shared.security.middleware import (
    RequestIDMiddleware,
    RequestSizeLimitMiddleware,
    SecurityHeadersMiddleware,
)

from .config import get_settings
from .routes import auth, users, oauth


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator:
    settings = get_settings()
    setup_logging(
        service_name="auth-service",
        level=settings.LOG_LEVEL,
        environment=settings.ENVIRONMENT,
    )
    logger = get_logger("auth-service")
    logger.info(
        "Auth service starting",
        extra={"environment": settings.ENVIRONMENT},
    )

    # Dev mode: auto-create tables
    if settings.ENVIRONMENT != "production":
        from .dependencies import init_db
        await init_db()
        logger.info("Database tables created")

    yield
    logger.info("Auth service shutting down")


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="Kazana Auth Service",
        description="Authentication and authorization service",
        version="0.1.0",
        lifespan=lifespan,
        docs_url="/docs" if settings.ENVIRONMENT != "production" else None,
        redoc_url="/redoc" if settings.ENVIRONMENT != "production" else None,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.ALLOWED_ORIGINS,
        allow_origin_regex="|".join(settings.ALLOWED_ORIGINS_REGEX) if settings.ALLOWED_ORIGINS_REGEX else None,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
    )

    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=settings.ALLOWED_HOSTS,
    )

    # Order matters: outermost runs first (security headers wrap everything).
    app.add_middleware(RequestIDMiddleware)
    app.add_middleware(RequestSizeLimitMiddleware, max_bytes=2_000_000)
    app.add_middleware(SecurityHeadersMiddleware, **settings.security_headers)

    app.include_router(auth.router, prefix="/api/v1/auth", tags=["Authentication"])
    app.include_router(users.router, prefix="/api/v1/users", tags=["Users"])
    app.include_router(oauth.router, prefix="/api/v1/auth/oauth", tags=["OAuth"])

    @app.get("/health")
    async def health():
        return {"status": "healthy", "service": "auth-service"}

    @app.get("/metrics")
    async def metrics():
        return get_metrics()

    return app


app = create_app()
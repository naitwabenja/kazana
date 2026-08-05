"""Kazana API Gateway - the single entry point for all clients."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
import httpx

from kazana_shared.observability.logger import setup_logging, get_logger
from kazana_shared.observability.metrics import get_metrics
from kazana_shared.security.middleware import (
    RequestIDMiddleware,
    RequestSizeLimitMiddleware,
    SecurityHeadersMiddleware,
)

from .config import get_settings
from .routes import proxy


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator:
    settings = get_settings()
    setup_logging(
        service_name="gateway",
        level=settings.LOG_LEVEL,
        environment=settings.ENVIRONMENT,
    )
    logger = get_logger("gateway")
    logger.info("Gateway starting", extra={"environment": settings.ENVIRONMENT})
    app.state.http_client = httpx.AsyncClient(timeout=30.0)
    yield
    await app.state.http_client.aclose()
    logger.info("Gateway shutting down")


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="Kazana API Gateway",
        description="API Gateway for the Kazana platform",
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

    # Security middleware (outermost first).
    app.add_middleware(RequestIDMiddleware)
    app.add_middleware(
        RequestSizeLimitMiddleware, max_bytes=settings.MAX_REQUEST_BYTES
    )
    app.add_middleware(
        SecurityHeadersMiddleware,
        content_security_policy=(
            "default-src 'self'; frame-ancestors 'none'; object-src 'none'; "
            "base-uri 'self'; form-action 'self'"
        ),
    )

    app.include_router(proxy.router)

    @app.get("/health")
    async def health():
        return {
            "status": "healthy",
            "service": "gateway",
            "version": "0.1.0",
        }

    @app.get("/metrics")
    async def metrics():
        return get_metrics()

    return app


app = create_app()
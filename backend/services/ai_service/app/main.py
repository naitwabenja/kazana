"""Kazana AI Service - The core intelligence layer.

Coordinates:
- AI Career Coach (RAG, memory, agents)
- Skills Assessment Engine
- Learning Path Generator
- Recommendation Engine
- Semantic Search
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import StreamingResponse

from kazana_shared.observability.logger import setup_logging, get_logger
from kazana_shared.observability.metrics import get_metrics
from kazana_shared.security.middleware import (
    RequestIDMiddleware,
    RequestSizeLimitMiddleware,
    SecurityHeadersMiddleware,
)

from .config import get_settings
from .dependencies import enforce_rate_limit, get_current_user
from .routes import coach, assess, learn, recommend, search, mentor


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator:
    settings = get_settings()
    setup_logging(
        service_name="ai-service",
        level=settings.LOG_LEVEL,
        environment=settings.ENVIRONMENT,
    )
    logger = get_logger("ai-service")
    logger.info("AI service starting", extra={"environment": settings.ENVIRONMENT})
    yield
    logger.info("AI service shutting down")


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="Kazana AI Service",
        description="Core AI service for career coaching, assessment, learning, and recommendations",
        version="0.1.0",
        lifespan=lifespan,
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

    app.add_middleware(RequestIDMiddleware)
    app.add_middleware(RequestSizeLimitMiddleware, max_bytes=2_000_000)
    app.add_middleware(SecurityHeadersMiddleware)

    # Auth + rate limiting applied to all AI routes (AI calls are expensive).
    protected = [
        Depends(get_current_user),
    ]

    app.include_router(coach.router, prefix="/api/v1/ai/coach", tags=["AI Career Coach"], dependencies=protected)
    app.include_router(assess.router, prefix="/api/v1/ai/assess", tags=["AI Assessment"], dependencies=protected)
    app.include_router(learn.router, prefix="/api/v1/ai/learn", tags=["AI Learning"], dependencies=protected)
    app.include_router(recommend.router, prefix="/api/v1/ai/recommend", tags=["AI Recommendations"], dependencies=protected)
    app.include_router(search.router, prefix="/api/v1/ai/search", tags=["AI Search"], dependencies=protected)
    app.include_router(mentor.router, prefix="/api/v1/ai/mentor", tags=["AI Mentor"], dependencies=protected)

    @app.middleware("http")
    async def _ai_rate_limit(request: Request, call_next):
        if request.url.path.startswith("/api/v1/ai"):
            await enforce_rate_limit(request)
        return await call_next(request)

    @app.get("/health")
    async def health():
        return {"status": "healthy", "service": "ai-service", "default_model": settings.DEFAULT_MODEL}

    @app.get("/metrics")
    async def metrics():
        return get_metrics()

    return app


app = create_app()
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

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from kazana_shared.observability.logger import setup_logging, get_logger
from kazana_shared.observability.metrics import get_metrics

from .config import get_settings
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
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(coach.router, prefix="/api/v1/ai/coach", tags=["AI Career Coach"])
    app.include_router(assess.router, prefix="/api/v1/ai/assess", tags=["AI Assessment"])
    app.include_router(learn.router, prefix="/api/v1/ai/learn", tags=["AI Learning"])
    app.include_router(recommend.router, prefix="/api/v1/ai/recommend", tags=["AI Recommendations"])
    app.include_router(search.router, prefix="/api/v1/ai/search", tags=["AI Search"])
    app.include_router(mentor.router, prefix="/api/v1/ai/mentor", tags=["AI Mentor"])

    @app.get("/health")
    async def health():
        return {"status": "healthy", "service": "ai-service", "default_model": settings.DEFAULT_MODEL}

    @app.get("/metrics")
    async def metrics():
        return get_metrics()

    return app


app = create_app()
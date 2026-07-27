"""Microservice scaffolds for remaining services.

Each service follows the same pattern as auth_service:
- app/main.py - FastAPI app
- app/__init__.py
- app/config.py - pydantic-settings
- app/models.py - SQLAlchemy/MongoDB models
- app/schemas.py - Pydantic schemas
- app/dependencies.py - DI
- app/routes/ - API routes
- tests/
"""

FASTAPI_SERVICE_TEMPLATE = '''
"""app/main.py"""

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from kazana_shared.observability.logger import setup_logging, get_logger
from kazana_shared.observability.metrics import get_metrics

from .config import get_settings


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator:
    settings = get_settings()
    setup_logging(
        service_name=settings.SERVICE_NAME,
        level=settings.LOG_LEVEL,
        environment=settings.ENVIRONMENT,
    )
    logger = get_logger(settings.SERVICE_NAME)
    logger.info(f"{{settings.SERVICE_NAME}} starting")
    yield
    logger.info(f"{{settings.SERVICE_NAME}} shutting down")


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=f"Kazana {{settings.SERVICE_NAME.replace('-', ' ').title()}}",
        description=f"{{settings.SERVICE_NAME}} microservice",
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

    @app.get("/health")
    async def health():
        return {{"status": "healthy", "service": settings.SERVICE_NAME}}

    @app.get("/metrics")
    async def metrics():
        return get_metrics()

    return app


app = create_app()
'''
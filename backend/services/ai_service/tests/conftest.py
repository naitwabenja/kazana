"""Test configuration for the AI service.

All /api/v1/ai routes require a valid access token, so the client fixture
attaches one generated with the same settings the service validates against.
"""

import pytest
from httpx import ASGITransport, AsyncClient

from kazana_shared.security.jwt import TokenConfig, TokenService

from app.main import app
from app.dependencies import get_rate_limiter


@pytest.fixture
def auth_headers() -> dict[str, str]:
    cfg = TokenConfig(
        secret_key="change-me-in-production",
        algorithm="HS256",
        issuer="kazana",
        audience="kazana-api",
        access_token_expire_minutes=30,
        refresh_token_expire_days=7,
    )
    token_service = TokenService(cfg)
    token = token_service.create_access_token(subject="test-user-123")
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def client(auth_headers: dict[str, str]):
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://localhost",
        headers=auth_headers,
    ) as ac:
        yield ac


@pytest.fixture(autouse=True)
async def _reset_rate_limits():
    await get_rate_limiter().reset()
    yield
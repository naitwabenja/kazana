"""Test configuration for the auth service."""

import os
import tempfile

_db_path = os.path.join(tempfile.gettempdir(), "kazana_test_auth.db")
if os.path.exists(_db_path):
    os.remove(_db_path)

os.environ.setdefault("DATABASE_URL", f"sqlite+aiosqlite:///{_db_path}")
os.environ.setdefault("REDIS_URL", "")

import pytest


@pytest.fixture(scope="session", autouse=True)
async def _init_db():
    from app.dependencies import init_db

    await init_db()
    yield


@pytest.fixture(autouse=True)
async def _reset_rate_limits():
    from app.dependencies import get_rate_limiter

    await get_rate_limiter().reset()
    yield
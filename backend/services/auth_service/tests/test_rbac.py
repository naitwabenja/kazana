"""Tests for RBAC enforcement on admin endpoints."""

import pytest
from app.main import app
from httpx import ASGITransport, AsyncClient


@pytest.fixture
async def client():
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://localhost",
    ) as ac:
        yield ac


async def _register_and_login(client: AsyncClient, email: str) -> dict:
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "KazanaPass123!",
            "display_name": "RBAC User",
        },
    )
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "KazanaPass123!"},
    )
    return response.json()


@pytest.mark.asyncio
async def test_regular_user_cannot_list_users(client):
    tokens = await _register_and_login(client, "rbac-student@kazana.app")
    response = await client.get(
        "/api/v1/users/",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_regular_user_cannot_change_roles(client):
    tokens = await _register_and_login(client, "rbac-student2@kazana.app")
    response = await client.patch(
        "/api/v1/users/some-user-id/roles",
        json=["admin"],
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_jwt_carries_student_role(client):
    tokens = await _register_and_login(client, "rbac-role-check@kazana.app")
    from app.dependencies import get_token_service

    payload = get_token_service().verify_token(tokens["access_token"])
    assert payload.get("role") == "student"


@pytest.mark.asyncio
async def test_admin_can_promote_and_list(client):
    from app.dependencies import get_settings
    from sqlalchemy import select

    settings = get_settings()
    admin_email = "rbac-admin@kazana.app"
    tokens = await _register_and_login(client, admin_email)

    from app.models import UserModel

    engine_kwargs = {}
    if "sqlite" in settings.DATABASE_URL:
        engine_kwargs["connect_args"] = {"check_same_thread": False}
    from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
    from sqlalchemy.orm import sessionmaker

    engine = create_async_engine(settings.DATABASE_URL, **engine_kwargs)
    async_factory = sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    async with async_factory() as session:
        result = await session.execute(
            select(UserModel).where(UserModel.email == admin_email)
        )
        user = result.scalar_one()

        from app.models import user_roles

        await session.execute(
            user_roles.delete().where(user_roles.c.user_id == user.id)
        )
        await session.execute(
            user_roles.insert().values(user_id=user.id, role="admin")
        )
        await session.commit()
    await engine.dispose()

    # Re-login so the fresh access token carries the elevated 'admin' role.
    tokens = (await client.post(
        "/api/v1/auth/login",
        json={"email": admin_email, "password": "KazanaPass123!"},
    )).json()

    admin_headers = {"Authorization": f"Bearer {tokens['access_token']}"}

    target_email = "rbac-target@kazana.app"
    await _register_and_login(client, target_email)

    promote = await client.patch(
        f"/api/v1/users/{user.id}/roles",
        json=["admin"],
        headers=admin_headers,
    )
    assert promote.status_code == 200
    assert "admin" in promote.json()["roles"]

    listing = await client.get(
        "/api/v1/users/",
        headers=admin_headers,
    )
    assert listing.status_code == 200
    emails = [u["email"] for u in listing.json()]
    assert target_email in emails

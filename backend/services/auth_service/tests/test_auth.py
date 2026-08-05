"""Tests for auth service."""

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.fixture
async def client():
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://localhost",
    ) as ac:
        yield ac


@pytest.mark.asyncio
async def test_health_endpoint(client):
    response = await client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["service"] == "auth-service"


@pytest.mark.asyncio
async def test_register_user(client):
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "test@kazana.app",
            "password": "KazanaPass123!",
            "display_name": "Test User",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "test@kazana.app"
    assert data["display_name"] == "Test User"
    assert "id" in data


@pytest.mark.asyncio
async def test_register_duplicate_email(client):
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "dupe@kazana.app",
            "password": "KazanaPass123!",
            "display_name": "Duplicate",
        },
    )
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "dupe@kazana.app",
            "password": "KazanaPass456!",
            "display_name": "Duplicate 2",
        },
    )
    assert response.status_code == 409
    assert "already registered" in response.json()["detail"]


@pytest.mark.asyncio
async def test_login_success(client):
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "login@kazana.app",
            "password": "KazanaPass123!",
            "display_name": "Login User",
        },
    )
    response = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "login@kazana.app",
            "password": "KazanaPass123!",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "Bearer"


@pytest.mark.asyncio
async def test_login_invalid_password(client):
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "wrongpw@kazana.app",
            "password": "KazanaPass123!",
            "display_name": "Wrong PW",
        },
    )
    response = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "wrongpw@kazana.app",
            "password": "WrongPass123",
        },
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_get_current_user(client):
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "me@kazana.app",
            "password": "KazanaPass123!",
            "display_name": "Me",
        },
    )
    login_response = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "me@kazana.app",
            "password": "KazanaPass123!",
        },
    )
    token = login_response.json()["access_token"]

    response = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    assert response.json()["email"] == "me@kazana.app"


@pytest.mark.asyncio
async def test_refresh_token(client):
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "refresh@kazana.app",
            "password": "KazanaPass123!",
            "display_name": "Refresh",
        },
    )
    login_response = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "refresh@kazana.app",
            "password": "KazanaPass123!",
        },
    )
    refresh_token = login_response.json()["refresh_token"]

    response = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert response.status_code == 200
    assert "access_token" in response.json()


@pytest.mark.asyncio
async def test_change_password(client):
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "changepw@kazana.app",
            "password": "KazanaPass123!",
            "display_name": "Change PW",
        },
    )
    login_response = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "changepw@kazana.app",
            "password": "KazanaPass123!",
        },
    )
    token = login_response.json()["access_token"]

    response = await client.post(
        "/api/v1/auth/change-password",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "current_password": "KazanaPass123!",
            "new_password": "NewKazanaPass456!",
        },
    )
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_invalid_token(client):
    response = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer invalid_token_here"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_register_weak_password(client):
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "weak@kazana.app",
            "password": "short",
            "display_name": "Weak",
        },
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_logout(client):
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "logout@kazana.app",
            "password": "KazanaPass123!",
            "display_name": "Logout",
        },
    )
    login_response = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "logout@kazana.app",
            "password": "KazanaPass123!",
        },
    )
    token = login_response.json()["access_token"]
    refresh = login_response.json()["refresh_token"]

    response = await client.post(
        "/api/v1/auth/logout",
        headers={"Authorization": f"Bearer {token}"},
        json={"refresh_token": refresh},
    )
    assert response.status_code == 200

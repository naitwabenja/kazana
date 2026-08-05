"""Tests for AI service."""

import pytest
import httpx
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.fixture
async def client():
    token = _make_auth_token()
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://localhost",
        headers={"Authorization": f"Bearer {token}"},
    ) as ac:
        yield ac


def _make_auth_token() -> str:
    from kazana_shared.security.jwt import TokenConfig, TokenService

    cfg = TokenConfig(
        secret_key="change-me-in-production",
        algorithm="HS256",
        issuer="kazana",
        audience="kazana-api",
        access_token_expire_minutes=30,
        refresh_token_expire_days=7,
    )
    return TokenService(cfg).create_access_token(subject="test-user-123")


@pytest.mark.asyncio
async def test_health_endpoint(client):
    response = await client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"


@pytest.mark.asyncio
async def test_chat_endpoint(client):
    response = await client.post(
        "/api/v1/ai/coach/chat",
        json={
            "message": "What skills should I learn to become a web developer?",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert "reply" in data
    assert "conversation_id" in data


@pytest.mark.asyncio
async def test_chat_with_conversation(client):
    response1 = await client.post(
        "/api/v1/ai/coach/chat",
        json={"message": "Hello, I want to learn coding"},
    )
    conv_id = response1.json()["conversation_id"]

    response2 = await client.post(
        "/api/v1/ai/coach/chat",
        json={
            "message": "What should I learn first?",
            "conversation_id": conv_id,
        },
    )
    assert response2.status_code == 200
    assert response2.json()["conversation_id"] == conv_id


@pytest.mark.asyncio
async def test_list_challenges(client):
    response = await client.get("/api/v1/ai/assess/challenges")
    assert response.status_code == 200
    data = response.json()
    assert len(data) > 0
    assert data[0]["challenge_id"] is not None


@pytest.mark.asyncio
async def test_get_challenge(client):
    response = await client.get("/api/v1/ai/assess/challenges/landing_page")
    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "Build a Landing Page"
    assert "deliverables" in data


@pytest.mark.asyncio
async def test_submit_assessment(client):
    response = await client.post(
        "/api/v1/ai/assess/submit",
        json={
            "challenge_id": "landing_page",
            "content": "Created a responsive landing page with HTML, CSS, and JavaScript.",
            "notes": "Used flexbox for layout",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert "assessment_id" in data
    assert "feedback" in data


@pytest.mark.asyncio
async def test_generate_learning_path(client):
    response = await client.post(
        "/api/v1/ai/learn/path",
        json={
            "target_role": "Data Analyst",
            "current_skills": ["Excel", "SQL basics"],
            "time_commitment": "15 hours/week",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert "path_id" in data
    assert "modules" in data


@pytest.mark.asyncio
async def test_mentor_review(client):
    response = await client.post(
        "/api/v1/ai/mentor/review",
        json={
            "project_type": "code",
            "content": "def hello():\n    print('Hello World')",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert "detailed_feedback" in data
    assert "overall_rating" in data


@pytest.mark.asyncio
async def test_semantic_search(client):
    response = await client.get(
        "/api/v1/ai/search/all",
        params={"q": "web developer", "type": "all"},
    )
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)


@pytest.mark.asyncio
async def test_analyze_profile(client):
    response = await client.post(
        "/api/v1/ai/coach/analyze",
        json={"profile_data": {"skills": ["Python", "SQL"], "years_experience": 3}},
    )
    assert response.status_code == 200
    data = response.json()
    assert "personality_type" in data
    assert "recommended_careers" in data


@pytest.mark.asyncio
async def test_get_conversation_history(client):
    chat = await client.post(
        "/api/v1/ai/coach/chat",
        json={"message": "Test message"},
    )
    conv_id = chat.json()["conversation_id"]

    response = await client.get(f"/api/v1/ai/coach/history/{conv_id}")
    assert response.status_code == 200
    assert len(response.json()) > 0


@pytest.mark.asyncio
async def test_recommend_projects(client):
    response = await client.post(
        "/api/v1/ai/recommend/projects",
        json={"context": "web development"},
    )
    assert response.status_code == 200
    assert "recommendations" in response.json()
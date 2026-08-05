"""Recommendation engine routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from kazana_shared.interfaces.ai_provider import (
    AICompletionRequest,
    AIMessage,
    AIProvider,
)
from kazana_shared.observability.logger import get_logger
from kazana_shared.observability.metrics import (
    ai_request_duration_seconds,
    ai_requests_total,
)
from kazana_shared.security.pii import sanitize_pii
from pydantic import BaseModel

from ..dependencies import get_ai_provider, get_current_user

router = APIRouter()
logger = get_logger("ai-service.recommend")


class RecommendRequest(BaseModel):
    context: str = ""
    top_k: int = 10


@router.post("/projects")
async def recommend_projects(
    request: RecommendRequest,
    ai_provider: AIProvider = Depends(get_ai_provider),
    current_user: dict = Depends(get_current_user),
) -> dict:
    """AI-powered project recommendations based on user profile."""
    user_id = current_user.get("sub", "unknown")
    with ai_request_duration_seconds.labels(
        provider=ai_provider.get_provider_name(),
        model=ai_provider.get_model_name(),
    ).time():
        ai_requests_total.labels(
            provider=ai_provider.get_provider_name(),
            model=ai_provider.get_model_name(),
        ).inc()

        system_prompt = "You are a project recommendation AI. Match users to projects based on skills."
        messages = [AIMessage(role="user", content=f"Recommend projects for user {user_id}. Context: {sanitize_pii(request.context)}")]
        ai_request = AICompletionRequest(messages=messages, system_prompt=system_prompt, temperature=0.3)
        response = await ai_provider.complete(ai_request)

    return {"recommendations": response.content}


@router.post("/mentors")
async def recommend_mentors(
    request: RecommendRequest,
    ai_provider: AIProvider = Depends(get_ai_provider),
    current_user: dict = Depends(get_current_user),
) -> dict:
    """AI-powered mentor recommendations."""
    user_id = current_user.get("sub", "unknown")
    with ai_request_duration_seconds.labels(
        provider=ai_provider.get_provider_name(),
        model=ai_provider.get_model_name(),
    ).time():
        ai_requests_total.labels(
            provider=ai_provider.get_provider_name(),
            model=ai_provider.get_model_name(),
        ).inc()

        system_prompt = "You are a mentor matching AI. Connect users with relevant mentors."
        messages = [AIMessage(role="user", content=f"Recommend mentors for user {user_id} in context: {sanitize_pii(request.context)}")]
        ai_request = AICompletionRequest(messages=messages, system_prompt=system_prompt, temperature=0.3)
        response = await ai_provider.complete(ai_request)

    return {"recommendations": response.content}


@router.post("/courses")
async def recommend_courses(
    request: RecommendRequest,
    ai_provider: AIProvider = Depends(get_ai_provider),
    current_user: dict = Depends(get_current_user),
) -> dict:
    """AI-powered course recommendations."""
    user_id = current_user.get("sub", "unknown")
    with ai_request_duration_seconds.labels(
        provider=ai_provider.get_provider_name(),
        model=ai_provider.get_model_name(),
    ).time():
        ai_requests_total.labels(
            provider=ai_provider.get_provider_name(),
            model=ai_provider.get_model_name(),
        ).inc()

        system_prompt = "You are a course recommendation AI. Suggest relevant courses based on skill gaps."
        messages = [AIMessage(role="user", content=f"Recommend courses for user {user_id}. Context: {sanitize_pii(request.context)}")]
        ai_request = AICompletionRequest(messages=messages, system_prompt=system_prompt, temperature=0.3)
        response = await ai_provider.complete(ai_request)

    return {"recommendations": response.content}

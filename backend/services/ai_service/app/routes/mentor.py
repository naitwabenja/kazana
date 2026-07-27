"""AI Mentor - Reviews work before submission and provides improvement suggestions."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from kazana_shared.interfaces.ai_provider import (
    AICompletionRequest,
    AIMessage,
    AIProvider,
)
from kazana_shared.observability.logger import get_logger
from kazana_shared.observability.metrics import (
    ai_requests_total,
    ai_request_duration_seconds,
)

from ..dependencies import get_ai_provider

router = APIRouter()
logger = get_logger("ai-service.mentor")


class ReviewRequest(BaseModel):
    project_type: str = Field(..., description="Type of project: code, design, writing, strategy")
    content: str = Field(..., min_length=10, max_length=50000)
    context: str = ""


class ReviewResponse(BaseModel):
    overall_rating: int
    strengths: list[str]
    improvements: list[str]
    suggestions: list[str]
    detailed_feedback: str
    estimated_quality_score: float


@router.post("/review", response_model=ReviewResponse)
async def review_work(
    review_request: ReviewRequest,
    ai_provider: AIProvider = Depends(get_ai_provider),
) -> ReviewResponse:
    """AI mentor reviews work before submission and provides improvement suggestions."""
    with ai_request_duration_seconds.labels(
        provider=ai_provider.get_provider_name(),
        model=ai_provider.get_model_name(),
    ).time():
        ai_requests_total.labels(
            provider=ai_provider.get_provider_name(),
            model=ai_provider.get_model_name(),
        ).inc()

        system_prompt = (
            f"You are an expert {review_request.project_type} mentor. Review the submitted work "
            "and provide constructive, actionable feedback. Be specific about what works well and "
            "what needs improvement. Suggest concrete changes."
        )

        messages = [
            AIMessage(
                role="user",
                content=f"Please review this {review_request.project_type}:\n\n{review_request.content}\n\nContext: {review_request.context}",
            )
        ]

        ai_request = AICompletionRequest(
            messages=messages,
            system_prompt=system_prompt,
            temperature=0.4,
            max_tokens=2048,
        )

        response = await ai_provider.complete(ai_request)

        import json
        try:
            result = json.loads(response.content)
        except json.JSONDecodeError:
            result = {
                "overall_rating": 3,
                "strengths": [],
                "improvements": [],
                "suggestions": [],
                "detailed_feedback": response.content,
                "estimated_quality_score": 0.5,
            }

        return ReviewResponse(
            overall_rating=result.get("overall_rating", 3),
            strengths=result.get("strengths", []),
            improvements=result.get("improvements", []),
            suggestions=result.get("suggestions", []),
            detailed_feedback=result.get("detailed_feedback", response.content),
            estimated_quality_score=result.get("estimated_quality_score", 0.5),
        )
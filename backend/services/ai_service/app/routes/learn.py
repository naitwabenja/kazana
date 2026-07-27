"""AI Learning Engine - Adaptive learning path generation."""

from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException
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
logger = get_logger("ai-service.learn")


class LearningPathRequest(BaseModel):
    target_role: str = Field(..., min_length=2, max_length=200)
    current_skills: list[str] = Field(default_factory=list)
    time_commitment: str = "20 hours/week"
    preferred_style: str = "mixed"
    budget: str = "free"


class LearningModule(BaseModel):
    title: str
    description: str
    duration_weeks: int
    skills_gained: list[str]
    resources: list[dict]
    projects: list[str]


class LearningPathResponse(BaseModel):
    path_id: str
    title: str
    description: str
    estimated_duration_months: int
    modules: list[LearningModule]
    milestones: list[dict]
    difficulty: str
    alternative_paths: list[str]


@router.post("/path", response_model=LearningPathResponse)
async def generate_learning_path(
    path_request: LearningPathRequest,
    ai_provider: AIProvider = Depends(get_ai_provider),
) -> LearningPathResponse:
    """Generate an adaptive learning path for a target role."""
    with ai_request_duration_seconds.labels(
        provider=ai_provider.get_provider_name(),
        model=ai_provider.get_model_name(),
    ).time():
        ai_requests_total.labels(
            provider=ai_provider.get_provider_name(),
            model=ai_provider.get_model_name(),
        ).inc()

        system_prompt = (
            "You are an expert learning path designer. Create a detailed, practical learning path "
            "for someone entering a new career. The path should be realistic for the Kenyan/East African "
            "context, focusing on affordable resources (free courses, local bootcamps, open-source tools).\n\n"
            "For each module provide:\n"
            "- Title and description\n"
            "- Duration in weeks\n"
            "- Skills gained\n"
            "- Specific free/affordable resources (URLs where possible)\n"
            "- Practical projects to build portfolio\n\n"
            "Respond in JSON format with: title, description, estimated_duration_months, modules, "
            "milestones, difficulty, alternative_paths"
        )

        messages = [
            AIMessage(
                role="user",
                content=(
                    f"Target Role: {path_request.target_role}\n"
                    f"Current Skills: {', '.join(path_request.current_skills) if path_request.current_skills else 'None'}\n"
                    f"Time Commitment: {path_request.time_commitment}\n"
                    f"Preferred Learning Style: {path_request.preferred_style}\n"
                    f"Budget: {path_request.budget}\n\n"
                    "Create a comprehensive learning path."
                ),
            )
        ]

        ai_request = AICompletionRequest(
            messages=messages,
            system_prompt=system_prompt,
            temperature=0.4,
            max_tokens=4096,
        )

        response = await ai_provider.complete(ai_request)

        try:
            result = json.loads(response.content)
            modules = [
                LearningModule(
                    title=m["title"],
                    description=m.get("description", ""),
                    duration_weeks=m.get("duration_weeks", 4),
                    skills_gained=m.get("skills_gained", []),
                    resources=m.get("resources", []),
                    projects=m.get("projects", []),
                )
                for m in result.get("modules", [])
            ]

            return LearningPathResponse(
                path_id=f"path_{path_request.target_role.lower().replace(' ', '_')}",
                title=result.get("title", f"Path to {path_request.target_role}"),
                description=result.get("description", ""),
                estimated_duration_months=result.get("estimated_duration_months", 12),
                modules=modules,
                milestones=result.get("milestones", []),
                difficulty=result.get("difficulty", "intermediate"),
                alternative_paths=result.get("alternative_paths", []),
            )
        except json.JSONDecodeError:
            logger.error("Failed to parse learning path as JSON")
            raise HTTPException(
                status_code=500,
                detail="Learning path generation failed",
            )
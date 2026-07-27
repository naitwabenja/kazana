"""AI Skills Assessment Engine - Practical challenge evaluation."""

from __future__ import annotations

import json
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from pydantic import BaseModel, Field

from kazana_shared.domain.assessment import (
    AssessmentType,
    AssessmentFeedback,
    EvaluationCriteria,
)
from kazana_shared.interfaces.ai_provider import (
    AICompletionRequest,
    AIMessage,
    AIProvider,
)
from kazana_shared.observability.logger import get_logger
from kazana_shared.observability.metrics import (
    ai_requests_total,
    ai_request_duration_seconds,
    assessments_total,
)

from ..dependencies import get_ai_provider

router = APIRouter()
logger = get_logger("ai-service.assess")


class ChallengeResponse(BaseModel):
    challenge_id: str
    challenge_type: AssessmentType
    title: str
    description: str
    instructions: str
    duration_minutes: int
    deliverables: list[str]
    evaluation_criteria: list[str]


class SubmissionRequest(BaseModel):
    challenge_id: str
    content: str = ""
    github_url: str = ""
    notes: str = ""


class SubmissionResponse(BaseModel):
    assessment_id: str
    feedback: AssessmentFeedback


CHALLENGE_TEMPLATES = {
    "landing_page": {
        "title": "Build a Landing Page",
        "type": AssessmentType.PRACTICAL_CHALLENGE,
        "description": "Create a responsive landing page for a small business",
        "instructions": (
            "Design and build a landing page for 'Mama's Kitchen', a local catering business. "
            "The page should showcase their services, menu highlights, customer testimonials, "
            "and a contact form. Use HTML, CSS, and JavaScript. Make it mobile-responsive."
        ),
        "duration_minutes": 120,
        "deliverables": ["HTML file", "CSS file", "JavaScript file", "Screenshot"],
        "evaluation_criteria": [
            "Visual design and layout",
            "Responsiveness",
            "Code quality",
            "Load time optimization",
            "Accessibility",
        ],
    },
    "data_analysis": {
        "title": "Analyze Sales Data",
        "type": AssessmentType.PRACTICAL_CHALLENGE,
        "description": "Analyze a sales dataset and provide insights",
        "instructions": (
            "You are given a CSV file with 6 months of sales data for a retail shop. "
            "Clean the data, identify trends, calculate key metrics (total sales, average order value, "
            "top products, seasonal patterns), and create 3 visualizations. "
            "Provide a brief business report with your findings."
        ),
        "duration_minutes": 90,
        "deliverables": ["Cleaned dataset", "Analysis script", "Visualizations", "Business report"],
        "evaluation_criteria": [
            "Data cleaning accuracy",
            "Analytical depth",
            "Visualization quality",
            "Business insight quality",
            "Code clarity",
        ],
    },
    "api_build": {
        "title": "Build a REST API",
        "type": AssessmentType.PRACTICAL_CHALLENGE,
        "description": "Create a REST API for a task management system",
        "instructions": (
            "Build a REST API for a simple task management system. "
            "Include endpoints for creating, reading, updating, and deleting tasks. "
            "Tasks should have title, description, status, priority, and due date. "
            "Add authentication, input validation, and error handling. Use Python or Node.js."
        ),
        "duration_minutes": 180,
        "deliverables": ["API code", "API documentation", "Test cases", "Postman collection"],
        "evaluation_criteria": [
            "API design",
            "Code organization",
            "Error handling",
            "Authentication",
            "Testing",
            "Documentation",
        ],
    },
}


@router.get("/challenges", response_model=list[ChallengeResponse])
async def list_challenges():
    """List available assessment challenges."""
    challenges = []
    for challenge_id, template in CHALLENGE_TEMPLATES.items():
        challenges.append(
            ChallengeResponse(
                challenge_id=challenge_id,
                challenge_type=template["type"],
                title=template["title"],
                description=template["description"],
                instructions=template["instructions"],
                duration_minutes=template["duration_minutes"],
                deliverables=template["deliverables"],
                evaluation_criteria=template["evaluation_criteria"],
            )
        )
    return challenges


@router.get("/challenges/{challenge_id}", response_model=ChallengeResponse)
async def get_challenge(challenge_id: str):
    """Get a specific challenge by ID."""
    template = CHALLENGE_TEMPLATES.get(challenge_id)
    if not template:
        raise HTTPException(status_code=404, detail="Challenge not found")
    return ChallengeResponse(
        challenge_id=challenge_id,
        challenge_type=template["type"],
        title=template["title"],
        description=template["description"],
        instructions=template["instructions"],
        duration_minutes=template["duration_minutes"],
        deliverables=template["deliverables"],
        evaluation_criteria=template["evaluation_criteria"],
    )


@router.post("/submit", response_model=SubmissionResponse)
async def submit_assessment(
    submission: SubmissionRequest,
    ai_provider: AIProvider = Depends(get_ai_provider),
) -> SubmissionResponse:
    """Submit a completed challenge for AI evaluation."""
    template = CHALLENGE_TEMPLATES.get(submission.challenge_id)
    if not template:
        raise HTTPException(status_code=404, detail="Challenge not found")

    with ai_request_duration_seconds.labels(
        provider=ai_provider.get_provider_name(),
        model=ai_provider.get_model_name(),
    ).time():
        ai_requests_total.labels(
            provider=ai_provider.get_provider_name(),
            model=ai_provider.get_model_name(),
        ).inc()

        assessments_total.labels(type=submission.challenge_id).inc()

        system_prompt = (
            "You are an expert technical assessor. Evaluate the following submission for a practical "
            "challenge. Score each criterion from 0.0 to 1.0, provide specific strengths and areas "
            "for improvement, and write detailed feedback. Consider:\n"
            "- Accuracy: Does the work meet specifications?\n"
            "- Quality: How polished and professional is the result?\n"
            "- Speed: Was the solution efficient?\n"
            "- Creativity: Did the candidate show original thinking?\n"
            "- Maintainability: Is the code/design easy to maintain?\n"
            "- Communication: How well is the solution explained?\n"
            "- Problem-solving: How effectively were challenges addressed?\n\n"
            "Respond in JSON format with keys: criteria, strengths, improvements, detailed_feedback, "
            "overall_score, ai_confidence"
        )

        messages = [
            AIMessage(
                role="user",
                content=(
                    f"Challenge: {template['title']}\n"
                    f"Instructions: {template['instructions']}\n"
                    f"Submission Content:\n{submission.content}\n"
                    f"GitHub URL: {submission.github_url}\n"
                    f"Notes: {submission.notes}\n\n"
                    "Please evaluate this submission comprehensively."
                ),
            )
        ]

        ai_request = AICompletionRequest(
            messages=messages,
            system_prompt=system_prompt,
            temperature=0.3,
            max_tokens=2048,
        )

        response = await ai_provider.complete(ai_request)

        try:
            result = json.loads(response.content)
            criteria_data = result.get("criteria", {})
            criteria = EvaluationCriteria(
                accuracy=criteria_data.get("accuracy", 0.0),
                quality=criteria_data.get("quality", 0.0),
                speed=criteria_data.get("speed", 0.0),
                creativity=criteria_data.get("creativity", 0.0),
                maintainability=criteria_data.get("maintainability", 0.0),
                communication=criteria_data.get("communication", 0.0),
                problem_solving=criteria_data.get("problem_solving", 0.0),
            )

            feedback = AssessmentFeedback(
                overall_score=result.get("overall_score", criteria.overall_score),
                criteria=criteria,
                strengths=result.get("strengths", []),
                improvements=result.get("improvements", []),
                detailed_feedback=result.get("detailed_feedback", ""),
                ai_confidence=result.get("ai_confidence", 0.0),
            )

            return SubmissionResponse(
                assessment_id=f"assess_{submission.challenge_id}_{hash(submission.content) % 10000}",
                feedback=feedback,
            )
        except json.JSONDecodeError:
            logger.error("Failed to parse AI assessment as JSON")
            raise HTTPException(
                status_code=500,
                detail="AI evaluation failed to produce valid output",
            )
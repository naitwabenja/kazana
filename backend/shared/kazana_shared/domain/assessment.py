"""Assessment domain models for AI-powered skill evaluation."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class AssessmentType(str, Enum):
    PRACTICAL_CHALLENGE = "practical_challenge"
    CODE_REVIEW = "code_review"
    CASE_STUDY = "case_study"
    PORTFOLIO_REVIEW = "portfolio_review"
    LIVE_PROJECT = "live_project"
    VERBAL_ASSESSMENT = "verbal_assessment"


class AssessmentStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    SUBMITTED = "submitted"
    EVALUATING = "evaluating"
    COMPLETED = "completed"
    EXPIRED = "expired"


@dataclass(frozen=True)
class EvaluationCriteria:
    accuracy: float = 0.0
    quality: float = 0.0
    speed: float = 0.0
    creativity: float = 0.0
    maintainability: float = 0.0
    communication: float = 0.0
    problem_solving: float = 0.0

    @property
    def overall_score(self) -> float:
        weights = {
            "accuracy": 0.25,
            "quality": 0.20,
            "problem_solving": 0.20,
            "creativity": 0.10,
            "maintainability": 0.10,
            "speed": 0.05,
            "communication": 0.10,
        }
        return sum(
            getattr(self, k) * v for k, v in weights.items()
        )


@dataclass(frozen=True)
class AssessmentFeedback:
    overall_score: float
    criteria: EvaluationCriteria
    strengths: list[str] = field(default_factory=list)
    improvements: list[str] = field(default_factory=list)
    detailed_feedback: str = ""
    ai_confidence: float = 0.0
    assessed_by: str = "ai"
    assessed_at: datetime = field(default_factory=datetime.utcnow)
"""Learning domain models for adaptive learning paths."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class LearningPathStatus(str, Enum):
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    PAUSED = "paused"
    ABANDONED = "abandoned"


class ContentType(str, Enum):
    VIDEO = "video"
    ARTICLE = "article"
    INTERACTIVE = "interactive"
    QUIZ = "quiz"
    PROJECT = "project"
    EXTERNAL_COURSE = "external_course"


@dataclass(frozen=True)
class LearningModule:
    id: str
    title: str
    description: str
    skill_id: str
    content_type: ContentType
    content_url: str = ""
    duration_minutes: int = 0
    order: int = 0
    prerequisites: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class LearningMilestone:
    module_id: str
    title: str
    completed_at: Optional[datetime] = None
    score: Optional[float] = None
    time_spent_minutes: int = 0


@dataclass(frozen=True)
class LearningPath:
    id: str
    title: str
    description: str
    target_role: str
    target_skills: list[str] = field(default_factory=list)
    modules: list[LearningModule] = field(default_factory=list)
    milestones: list[LearningMilestone] = field(default_factory=list)
    estimated_duration_days: int = 0
    difficulty: str = "intermediate"
    is_adaptive: bool = True
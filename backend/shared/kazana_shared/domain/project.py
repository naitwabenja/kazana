"""Project domain models for the marketplace."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Optional


class ProjectStatus(str, Enum):
    DRAFT = "draft"
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    UNDER_REVIEW = "under_review"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    DISPUTED = "disputed"


class ProjectType(str, Enum):
    FIXED_PRICE = "fixed_price"
    HOURLY = "hourly"
    MILESTONE_BASED = "milestone_based"
    VOLUNTEER = "volunteer"
    INTERNSHIP = "internship"
    FULL_TIME = "full_time"
    CONTRACT = "contract"


class BudgetRange:
    min_amount: Decimal
    max_amount: Decimal
    currency: str


@dataclass(frozen=True)
class ProjectRequirement:
    skill_id: str
    skill_name: str
    minimum_level: str = "intermediate"
    required: bool = True


@dataclass(frozen=True)
class ProjectMilestone:
    title: str
    description: str
    due_date: datetime
    amount: Decimal
    is_completed: bool = False


@dataclass(frozen=True)
class ProjectAttachment:
    file_url: str
    file_type: str
    file_name: str
    file_size: int


@dataclass(frozen=True)
class ProjectDelivery:
    files: list[ProjectAttachment] = field(default_factory=list)
    github_url: str = ""
    demo_url: str = ""
    video_url: str = ""
    notes: str = ""
    reflection: str = ""
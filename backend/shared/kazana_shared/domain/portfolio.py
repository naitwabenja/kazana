"""Portfolio domain models for the immutable professional timeline."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class PortfolioEntryType(str, Enum):
    PROJECT = "project"
    ASSESSMENT = "assessment"
    CERTIFICATION = "certification"
    WORK_EXPERIENCE = "work_experience"
    EDUCATION = "education"
    ACHIEVEMENT = "achievement"


@dataclass(frozen=True)
class PortfolioMedia:
    media_type: str
    url: str
    thumbnail_url: str = ""
    description: str = ""


@dataclass(frozen=True)
class PortfolioEntry:
    id: str
    entry_type: PortfolioEntryType
    title: str
    description: str
    skills_demonstrated: list[str] = field(default_factory=list)
    technologies_used: list[str] = field(default_factory=list)
    media: list[PortfolioMedia] = field(default_factory=list)
    github_url: str = ""
    demo_url: str = ""
    client_rating: Optional[float] = None
    client_feedback: str = ""
    reflection: str = ""
    created_at: datetime = field(default_factory=datetime.utcnow)
    is_verified: bool = False
"""Skill domain models with knowledge graph relationships."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class SkillLevel(str, Enum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"
    EXPERT = "expert"
    VERIFIED_EXPERT = "verified_expert"


class SkillCategory(str, Enum):
    TECHNICAL = "technical"
    SOFT_SKILL = "soft_skill"
    CREATIVE = "creative"
    BUSINESS = "business"
    LANGUAGE = "language"
    TRADE = "trade"
    PROFESSIONAL = "professional"


@dataclass(frozen=True)
class Skill:
    id: str
    name: str
    category: SkillCategory
    description: str = ""
    aliases: list[str] = field(default_factory=list)
    parent_skill_id: Optional[str] = None
    subskills: list[str] = field(default_factory=list)
    related_technologies: list[str] = field(default_factory=list)
    related_occupations: list[str] = field(default_factory=list)
    demand_score: float = 0.0
    market_value: float = 0.0

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "category": self.category.value,
            "description": self.description,
            "aliases": self.aliases,
            "parent_skill_id": self.parent_skill_id,
            "subskills": self.subskills,
            "related_technologies": self.related_technologies,
            "related_occupations": self.related_occupations,
            "demand_score": self.demand_score,
            "market_value": self.market_value,
        }


@dataclass(frozen=True)
class UserSkill:
    skill_id: str
    skill_name: str
    level: SkillLevel
    confidence_score: float = 0.0
    years_experience: float = 0.0
    verified_by_assessment: bool = False
    assessment_score: Optional[float] = None
    endorsed_by: list[str] = field(default_factory=list)
    projects_completed: int = 0

    def to_dict(self) -> dict:
        return {
            "skill_id": self.skill_id,
            "skill_name": self.skill_name,
            "level": self.level.value,
            "confidence_score": self.confidence_score,
            "years_experience": self.years_experience,
            "verified_by_assessment": self.verified_by_assessment,
            "assessment_score": self.assessment_score,
            "endorsed_by": self.endorsed_by,
            "projects_completed": self.projects_completed,
        }
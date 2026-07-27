"""AI-powered semantic search routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel

from kazana_shared.interfaces.ai_provider import AIProvider
from kazana_shared.observability.logger import get_logger

from ..dependencies import get_ai_provider

router = APIRouter()
logger = get_logger("ai-service.search")


class SearchResult(BaseModel):
    id: str
    title: str
    description: str
    type: str
    score: float
    metadata: dict = {}


@router.get("/all")
async def semantic_search(
    q: str = Query(..., min_length=1, max_length=500),
    type: str = Query("all", regex="^(all|projects|people|skills|courses|mentors)$"),
    top_k: int = Query(10, ge=1, le=50),
) -> list[SearchResult]:
    """Semantic search across all platform entities."""
    # Return mock search results for Phase 1
    return [
        SearchResult(
            id="1",
            title="Web Developer",
            description="Build responsive websites using React and Next.js",
            type="skill",
            score=0.95,
        ),
        SearchResult(
            id="2",
            title="E-commerce Landing Page",
            description="Build a landing page for an online store",
            type="project",
            score=0.89,
        ),
    ]


@router.get("/projects")
async def search_projects(
    q: str = Query(..., min_length=1),
    top_k: int = Query(10, ge=1, le=50),
) -> list[SearchResult]:
    """Search for projects using semantic matching."""
    return []


@router.get("/people")
async def search_people(
    q: str = Query(..., min_length=1),
    top_k: int = Query(10, ge=1, le=50),
) -> list[SearchResult]:
    """Search for people by skills and portfolio."""
    return []
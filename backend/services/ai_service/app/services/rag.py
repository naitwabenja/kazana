"""RAG (Retrieval-Augmented Generation) service."""

from __future__ import annotations

from typing import Any, Optional

from ..config import get_settings


class RAGService:
    """Retrieval-Augmented Generation service.

    Retrieves relevant context from the knowledge base to augment AI responses.
    Uses vector embeddings for semantic search.
    """

    def __init__(self):
        self.settings = get_settings()

    def is_enabled(self) -> bool:
        return self.settings.RAG_ENABLED

    async def search(
        self, query: str, top_k: int = 5, filters: dict[str, Any] | None = None
    ) -> list[dict]:
        """Search the knowledge base for relevant context."""
        if not self.is_enabled():
            return []

        # Phase 1: Return mock results
        # Future: Use vector store for real semantic search
        return [
            {
                "title": "Career Development Guide",
                "content": "Focus on building practical skills through real projects. "
                          "The Kenyan job market values demonstrated ability over certificates.",
                "url": "/guides/career-development",
                "relevance": 0.92,
            },
            {
                "title": "In-Demand Skills 2025",
                "content": "Top skills in Kenya: Digital marketing,软件开发, data analysis, "
                          "graphic design, content writing, and AI/ML basics.",
                "url": "/guides/in-demand-skills",
                "relevance": 0.88,
            },
            {
                "title": "Freelance Success Guide",
                "content": "Build a strong portfolio, communicate clearly, deliver on time, "
                          "and ask for reviews. Start with smaller projects to build reputation.",
                "url": "/guides/freelance-success",
                "relevance": 0.85,
            },
        ][:top_k]
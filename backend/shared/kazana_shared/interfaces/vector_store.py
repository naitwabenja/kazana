"""Vector store abstraction for semantic search and embeddings."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Optional


@dataclass
class VectorDocument:
    id: str
    content: str
    metadata: dict[str, Any]
    embedding: list[float] | None = None


@dataclass
class SearchResult:
    document: VectorDocument
    score: float


class VectorStore(ABC):
    """Abstract vector store interface.

    Supports both local (FAISS) and cloud (Pinecone, Weaviate, Qdrant) backends.
    """

    @abstractmethod
    async def upsert(self, documents: list[VectorDocument]) -> None:
        ...

    @abstractmethod
    async def search(
        self,
        query_embedding: list[float],
        top_k: int = 10,
        filters: dict[str, Any] | None = None,
    ) -> list[SearchResult]:
        ...

    @abstractmethod
    async def delete(self, ids: list[str]) -> None:
        ...

    @abstractmethod
    async def get(self, doc_id: str) -> Optional[VectorDocument]:
        ...


class SearchService(ABC):
    """Unified search interface combining vector, keyword, and hybrid search."""

    @abstractmethod
    async def search(
        self,
        query: str,
        index: str,
        top_k: int = 10,
        filters: dict[str, Any] | None = None,
    ) -> list[SearchResult]:
        ...

    @abstractmethod
    async def index_document(self, index: str, document: VectorDocument) -> None:
        ...

    @abstractmethod
    async def reindex(self, index: str) -> None:
        ...
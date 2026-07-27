"""Generic repository interface following DDD repository pattern."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Generic, Optional, TypeVar

from .base_entity import AggregateRoot, Entity

TEntity = TypeVar("TEntity", bound=Entity)
TAggregate = TypeVar("TAggregate", bound=AggregateRoot)


class Repository(ABC, Generic[TEntity]):
    """Generic repository interface for domain entities.

    Repositories provide collection-like access to aggregates,
    abstracting the underlying persistence mechanism.
    """

    @abstractmethod
    async def add(self, entity: TEntity) -> TEntity:
        """Persist a new entity."""
        ...

    @abstractmethod
    async def get(self, entity_id: str) -> Optional[TEntity]:
        """Retrieve an entity by its ID."""
        ...

    @abstractmethod
    async def update(self, entity: TEntity) -> TEntity:
        """Update an existing entity."""
        ...

    @abstractmethod
    async def delete(self, entity_id: str) -> None:
        """Delete an entity by its ID."""
        ...

    @abstractmethod
    async def exists(self, entity_id: str) -> bool:
        """Check if an entity exists by its ID."""
        ...


class AggregateRepository(Repository[TAggregate], ABC):
    """Repository specifically for aggregate roots.

    Includes optimistic concurrency via version checking.
    """

    @abstractmethod
    async def get_by_version(
        self, entity_id: str, version: int
    ) -> Optional[TAggregate]:
        """Retrieve a specific version of an aggregate."""
        ...
"""Base entity with DDD-compliant identity management."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Generic, Optional, TypeVar
from uuid import uuid4

from .base_event import DomainEvent


TId = TypeVar("TId")


@dataclass
class Entity(ABC, Generic[TId]):
    """Base class for domain entities with identity equality.

    Two entities with the same ID are considered equal regardless
    of other attribute values.
    """

    id: TId = field(default_factory=lambda: uuid4())  # type: ignore
    _created_at: datetime = field(default_factory=datetime.utcnow, repr=False)
    _updated_at: datetime = field(default_factory=datetime.utcnow, repr=False)
    _domain_events: list[DomainEvent] = field(default_factory=list, repr=False)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Entity):
            return NotImplemented
        return self.id == other.id

    def __hash__(self) -> int:
        return hash(self.id)

    def touch(self) -> None:
        self._updated_at = datetime.utcnow()

    def register_event(self, event: DomainEvent) -> None:
        self._domain_events.append(event)

    def clear_events(self) -> list[DomainEvent]:
        events = list(self._domain_events)
        self._domain_events.clear()
        return events

    def to_dict(self) -> dict[str, Any]:
        result = {}
        for key, value in self.__dict__.items():
            if key.startswith("_"):
                continue
            if isinstance(value, datetime):
                result[key] = value.isoformat()
            else:
                result[key] = value
        result["id"] = str(self.id)
        result["entity_type"] = self.__class__.__name__
        return result


@dataclass
class AggregateRoot(Entity[TId]):
    """Base class for aggregate roots in the domain model.

    Aggregate roots are the consistency boundaries for transactions.
    All domain events should be registered on the root.
    """

    _version: int = field(default=1, repr=False)

    def increment_version(self) -> None:
        self._version += 1
        self.touch()
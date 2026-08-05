"""Base domain event for event-driven communication."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from uuid import uuid4


@dataclass
class DomainEvent:
    """Base class for all domain events.

    Events are immutable records of something that happened
    in the domain. They are used for event-driven communication
    between bounded contexts.
    """

    event_id: str = field(default_factory=lambda: str(uuid4()))
    event_type: str = field(init=False)
    occurred_at: datetime = field(default_factory=datetime.utcnow)
    aggregate_id: str = ""
    aggregate_type: str = ""

    def __post_init__(self) -> None:
        if not hasattr(self, "event_type") or not self.event_type:
            object.__setattr__(self, "event_type", self.__class__.__name__)

    def to_dict(self) -> dict[str, Any]:
        result = {
            "event_id": self.event_id,
            "event_type": self.event_type,
            "occurred_at": self.occurred_at.isoformat(),
            "aggregate_id": self.aggregate_id,
            "aggregate_type": self.aggregate_type,
        }
        for key, value in self.__dict__.items():
            if key in result:
                continue
            result[key] = value.isoformat() if isinstance(value, datetime) else value
        return result
"""Async messaging infrastructure for event-driven communication."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Callable, Optional


@dataclass
class Message:
    topic: str
    payload: dict[str, Any]
    message_id: str = ""
    correlation_id: str = ""
    source_service: str = ""
    timestamp: str = ""


class MessageBroker(ABC):
    """Abstract message broker interface."""

    @abstractmethod
    async def publish(self, topic: str, message: Message) -> None:
        ...

    @abstractmethod
    async def subscribe(
        self, topic: str, handler: Callable[[Message], Any]
    ) -> None:
        ...

    @abstractmethod
    async def start(self) -> None:
        ...

    @abstractmethod
    async def stop(self) -> None:
        ...


class EventBus:
    """In-process event bus for domain events.

    In production, this would be backed by RabbitMQ/Kafka/Redis Streams.
    The interface remains the same regardless of the underlying transport.
    """

    def __init__(self, broker: Optional[MessageBroker] = None):
        self._broker = broker
        self._handlers: dict[str, list[Callable]] = {}

    def register_handler(
        self, event_type: str, handler: Callable
    ) -> None:
        if event_type not in self._handlers:
            self._handlers[event_type] = []
        self._handlers[event_type].append(handler)

    async def publish(self, event: Any) -> None:
        event_type = event.__class__.__name__
        handlers = self._handlers.get(event_type, [])
        for handler in handlers:
            await handler(event)
        if self._broker:
            message = Message(
                topic=event_type,
                payload=event.to_dict(),
                message_id=event.event_id,
            )
            await self._broker.publish(event_type, message)
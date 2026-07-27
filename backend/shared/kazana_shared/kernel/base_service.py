"""Base domain service for stateless business logic."""

from __future__ import annotations

from abc import ABC


class DomainService(ABC):
    """Base class for domain services.

    Domain services contain business logic that doesn't naturally
    fit within an entity or value object. They are stateless.
    """
    pass
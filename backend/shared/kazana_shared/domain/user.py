"""User domain models."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class UserRole(str, Enum):
    STUDENT = "student"
    FREELANCER = "freelancer"
    BUSINESS = "business"
    RECRUITER = "recruiter"
    LEARNING_PROVIDER = "learning_provider"
    MENTOR = "mentor"
    ADMIN = "admin"
    ENTERPRISE = "enterprise"


class UserStatus(str, Enum):
    PENDING_VERIFICATION = "pending_verification"
    ACTIVE = "active"
    SUSPENDED = "suspended"
    DEACTIVATED = "deactivated"


@dataclass(frozen=True)
class Address:
    country: str
    city: str
    region: str = ""
    postal_code: str = ""
    timezone: str = "UTC"


@dataclass(frozen=True)
class SocialLink:
    platform: str
    url: str
    is_verified: bool = False


@dataclass(frozen=True)
class UserProfile:
    display_name: str
    bio: str = ""
    headline: str = ""
    avatar_url: str = ""
    phone: str = ""
    languages: list[str] = field(default_factory=list)
    address: Optional[Address] = None
    social_links: list[SocialLink] = field(default_factory=list)
    availability: str = ""

    def to_dict(self) -> dict:
        return {
            "display_name": self.display_name,
            "bio": self.bio,
            "headline": self.headline,
            "avatar_url": self.avatar_url,
            "phone": self.phone,
            "languages": self.languages,
            "address": self.address.to_dict() if self.address else None,
            "social_links": [s.to_dict() for s in self.social_links],
            "availability": self.availability,
        }
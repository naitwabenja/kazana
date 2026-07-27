"""Role-based access control."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional


class Permission(str, Enum):
    # User permissions
    READ_USER = "user:read"
    UPDATE_USER = "user:update"
    DELETE_USER = "user:delete"
    # Project permissions
    CREATE_PROJECT = "project:create"
    READ_PROJECT = "project:read"
    UPDATE_PROJECT = "project:update"
    DELETE_PROJECT = "project:delete"
    BID_PROJECT = "project:bid"
    # Assessment permissions
    CREATE_ASSESSMENT = "assessment:create"
    TAKE_ASSESSMENT = "assessment:take"
    EVALUATE_ASSESSMENT = "assessment:evaluate"
    # Portfolio permissions
    READ_PORTFOLIO = "portfolio:read"
    UPDATE_PORTFOLIO = "portfolio:update"
    VERIFY_PORTFOLIO = "portfolio:verify"
    # Admin permissions
    MANAGE_USERS = "admin:manage_users"
    MANAGE_PROJECTS = "admin:manage_projects"
    MANAGE_SYSTEM = "admin:manage_system"
    VIEW_ANALYTICS = "admin:view_analytics"
    MANAGE_FEATURE_FLAGS = "admin:manage_feature_flags"


@dataclass
class Role:
    name: str
    permissions: set[Permission] = field(default_factory=set)
    parent_role: Optional[str] = None


ROLES: dict[str, Role] = {
    "student": Role(
        name="student",
        permissions={
            Permission.READ_USER,
            Permission.UPDATE_USER,
            Permission.READ_PORTFOLIO,
            Permission.UPDATE_PORTFOLIO,
            Permission.TAKE_ASSESSMENT,
            Permission.READ_PROJECT,
            Permission.BID_PROJECT,
        },
    ),
    "freelancer": Role(
        name="freelancer",
        permissions={
            Permission.READ_USER,
            Permission.UPDATE_USER,
            Permission.READ_PORTFOLIO,
            Permission.UPDATE_PORTFOLIO,
            Permission.TAKE_ASSESSMENT,
            Permission.READ_PROJECT,
            Permission.CREATE_PROJECT,
            Permission.BID_PROJECT,
        },
    ),
    "business": Role(
        name="business",
        permissions={
            Permission.READ_USER,
            Permission.UPDATE_USER,
            Permission.READ_PORTFOLIO,
            Permission.READ_PROJECT,
            Permission.CREATE_PROJECT,
            Permission.UPDATE_PROJECT,
        },
    ),
    "recruiter": Role(
        name="recruiter",
        permissions={
            Permission.READ_USER,
            Permission.READ_PORTFOLIO,
            Permission.READ_PROJECT,
        },
    ),
    "admin": Role(
        name="admin",
        permissions={
            permission for permission in Permission
        },
    ),
}


class RBACService:
    """Role-based access control service."""

    def get_user_permissions(self, role_name: str) -> set[Permission]:
        role = ROLES.get(role_name)
        if not role:
            return set()
        permissions = set(role.permissions)
        if role.parent_role:
            permissions |= self.get_user_permissions(role.parent_role)
        return permissions

    def has_permission(self, role_name: str, permission: Permission) -> bool:
        return permission in self.get_user_permissions(role_name)

    def require_permission(
        self, role_name: str, permission: Permission
    ) -> None:
        if not self.has_permission(role_name, permission):
            raise PermissionError(
                f"Role '{role_name}' lacks permission '{permission.value}'"
            )

    def has_any_permission(
        self, role_name: str, permissions: list[Permission]
    ) -> bool:
        user_permissions = self.get_user_permissions(role_name)
        return any(p in user_permissions for p in permissions)
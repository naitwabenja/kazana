"""Dependency injection for the auth service."""

from __future__ import annotations

from typing import AsyncGenerator

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlalchemy.ext.asyncio import create_async_engine

from kazana_shared.security.jwt import TokenConfig, TokenService
from kazana_shared.security.rbac import RBACService, Permission

from .config import get_settings

_settings = get_settings()

_security_scheme = HTTPBearer(auto_error=False)

_token_config = TokenConfig(
    secret_key=_settings.JWT_SECRET_KEY,
    algorithm=_settings.JWT_ALGORITHM,
    access_token_expire_minutes=_settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES,
    refresh_token_expire_days=_settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS,
    issuer=_settings.JWT_ISSUER,
)

_token_service = TokenService(_token_config)
_rbac_service = RBACService()

_engine_kwargs: dict = {"echo": _settings.DEBUG}

if "sqlite" in _settings.DATABASE_URL:
    _engine_kwargs["connect_args"] = {"check_same_thread": False}
elif "postgresql" in _settings.DATABASE_URL:
    _engine_kwargs["pool_size"] = _settings.DATABASE_POOL_SIZE
    _engine_kwargs["max_overflow"] = _settings.DATABASE_MAX_OVERFLOW

_engine = create_async_engine(_settings.DATABASE_URL, **_engine_kwargs)
_async_session_factory = async_sessionmaker(
    _engine, class_=AsyncSession, expire_on_commit=False
)


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    async with _async_session_factory() as session:
        try:
            yield session
        finally:
            await session.close()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_security_scheme),
) -> dict:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        payload = _token_service.verify_token(credentials.credentials)
        if not _token_service.is_access_token(credentials.credentials):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token type",
            )
        return payload
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )


def require_permission(permission: Permission):
    async def permission_checker(current_user: dict = Depends(get_current_user)) -> dict:
        role = current_user.get("role", "student")
        try:
            _rbac_service.require_permission(role, permission)
            return current_user
        except PermissionError:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Missing required permission: {permission.value}",
            )
    return permission_checker


def get_token_service() -> TokenService:
    return _token_service


def get_rbac_service() -> RBACService:
    return _rbac_service


def get_session_factory():
    return _async_session_factory


async def init_db():
    """Create all tables for dev mode."""
    from .models import Base
    async with _engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
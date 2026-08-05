"""Dependency injection for the auth service."""

from __future__ import annotations

from collections.abc import AsyncGenerator
from pathlib import Path
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from kazana_shared.security.jwt import TokenConfig, TokenService
from kazana_shared.security.ratelimit import RateLimiter
from kazana_shared.security.rbac import Permission, RBACService
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from .config import get_settings
from .models import UserModel

_settings = get_settings()

_security_scheme = HTTPBearer(auto_error=False)


def _build_token_config() -> TokenConfig:
    kwargs = dict(
        algorithm=_settings.JWT_ALGORITHM,
        access_token_expire_minutes=_settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES,
        refresh_token_expire_days=_settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS,
        issuer=_settings.JWT_ISSUER,
        audience=_settings.JWT_AUDIENCE,
        secret_key=_settings.JWT_SECRET_KEY,
    )
    if _settings.JWT_ALGORITHM == "RS256":
        if not (_settings.JWT_PRIVATE_KEY_PATH and _settings.JWT_PUBLIC_KEY_PATH):
            raise RuntimeError(
                "RS256 requires JWT_PRIVATE_KEY_PATH and JWT_PUBLIC_KEY_PATH"
            )
        kwargs["private_key_pem"] = Path(
            _settings.JWT_PRIVATE_KEY_PATH
        ).read_text()
        kwargs["public_key_pem"] = Path(_settings.JWT_PUBLIC_KEY_PATH).read_text()
    return TokenConfig(**kwargs)


_token_config = _build_token_config()
_token_service = TokenService(_token_config)
_rbac_service = RBACService()

_engine_kwargs: dict = {"echo": _settings.DEBUG}

if "sqlite" in _settings.DATABASE_URL:
    _engine_kwargs["connect_args"] = {"check_same_thread": False}
elif "postgresql" in _settings.DATABASE_URL:
    _engine_kwargs["pool_size"] = _settings.DATABASE_POOL_SIZE
    _engine_kwargs["max_overflow"] = _settings.DATABASE_MAX_OVERFLOW
    _engine_kwargs["pool_pre_ping"] = _settings.DATABASE_POOL_PRE_PING

_engine = create_async_engine(_settings.DATABASE_URL, **_engine_kwargs)
_async_session_factory = async_sessionmaker(
    _engine, class_=AsyncSession, expire_on_commit=False
)


def _build_rate_limiter() -> RateLimiter:
    redis_client = None
    if _settings.USE_REDIS_RATE_LIMIT:
        try:
            import redis.asyncio as aioredis

            redis_client = aioredis.from_url(
                _settings.REDIS_URL, encoding="utf-8", decode_responses=True
            )
        except Exception:
            redis_client = None
    return RateLimiter(redis_client=redis_client)


_rate_limiter = _build_rate_limiter()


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


def current_user_uuid(current_user: dict) -> UUID:
    """Parse the JWT 'sub' claim into a UUID for DB lookups."""
    return UUID(current_user.get("sub"))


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


def get_rate_limiter() -> RateLimiter:
    return _rate_limiter


def get_settings_dep() -> Settings:
    return _settings


async def fetch_user_roles(session: AsyncSession, user_id) -> list[str]:
    """Return the user's roles (defaults to 'student')."""
    from .models import user_roles

    if not isinstance(user_id, UUID):
        user_id = UUID(str(user_id))
    result = await session.execute(
        select(user_roles.c.role).where(user_roles.c.user_id == user_id)
    )
    roles = [row[0] for row in result.fetchall()]
    if not roles:
        roles = ["student"]
    return roles


async def assign_default_roles(session: AsyncSession, user: UserModel) -> None:
    """Give a freshly registered user the default 'student' role."""
    from .models import user_roles

    await session.execute(user_roles.insert().values(user_id=user.id, role="student"))


async def init_db():
    """Create all tables for dev mode."""
    from .models import Base

    async with _engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

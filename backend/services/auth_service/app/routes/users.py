"""User management routes."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Response, status
from kazana_shared.security.rbac import Permission
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..dependencies import (
    current_user_uuid,
    fetch_user_roles,
    get_current_user,
    get_session,
    require_permission,
)
from ..models import UserModel
from ..schemas import UserResponse, UserUpdate

router = APIRouter()


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: str,
    session: AsyncSession = Depends(get_session),
    current_user: dict = Depends(get_current_user),
) -> UserResponse:
    try:
        uid = uuid.UUID(user_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid user ID",
        )

    result = await session.execute(select(UserModel).where(UserModel.id == uid))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    is_self = str(user.id) == current_user.get("sub")
    # Non-owners see only public profile fields (IDOR / privacy protection).
    return UserResponse(
        id=str(user.id),
        email=user.email if is_self else "",
        display_name=user.display_name,
        avatar_url=user.avatar_url,
        is_verified=is_self and user.is_verified,
        is_active=is_self and user.is_active,
        mfa_enabled=is_self and user.mfa_enabled,
        created_at=user.created_at,
    )


@router.patch("/me", response_model=UserResponse)
async def update_current_user(
    user_data: UserUpdate,
    session: AsyncSession = Depends(get_session),
    current_user: dict = Depends(get_current_user),
) -> UserResponse:
    result = await session.execute(
        select(UserModel).where(UserModel.id == current_user_uuid(current_user))
    )
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    update_data = user_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(user, field, value)

    await session.commit()
    await session.refresh(user)

    return UserResponse(
        id=str(user.id),
        email=user.email,
        display_name=user.display_name,
        avatar_url=user.avatar_url,
        is_verified=user.is_verified,
        is_active=user.is_active,
        mfa_enabled=user.mfa_enabled,
        created_at=user.created_at,
    )


@router.delete("/me")
async def delete_current_user(
    session: AsyncSession = Depends(get_session),
    current_user: dict = Depends(get_current_user),
) -> Response:
    result = await session.execute(
        select(UserModel).where(UserModel.id == current_user_uuid(current_user))
    )
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    await session.delete(user)
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/", response_model=list[UserResponse])
async def list_users(
    session: AsyncSession = Depends(get_session),
    current_user: dict = Depends(require_permission(Permission.MANAGE_USERS)),
) -> list[UserResponse]:
    """Admin-only: list all users."""
    result = await session.execute(select(UserModel).order_by(UserModel.created_at.desc()))
    users = result.scalars().all()
    return [
        UserResponse(
            id=str(u.id),
            email=u.email,
            display_name=u.display_name,
            avatar_url=u.avatar_url,
            is_verified=u.is_verified,
            is_active=u.is_active,
            mfa_enabled=u.mfa_enabled,
            roles=await fetch_user_roles(session, u.id),
            created_at=u.created_at,
        )
        for u in users
    ]


@router.patch("/{user_id}/roles", response_model=UserResponse)
async def update_user_roles(
    user_id: str,
    roles: list[str],
    session: AsyncSession = Depends(get_session),
    current_user: dict = Depends(require_permission(Permission.MANAGE_USERS)),
) -> UserResponse:
    """Admin-only: set a user's roles (e.g. promote to admin)."""
    from kazana_shared.security.rbac import ROLES

    from ..models import user_roles

    try:
        uid = uuid.UUID(user_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid user ID",
        )

    result = await session.execute(select(UserModel).where(UserModel.id == uid))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    unknown = [r for r in roles if r not in ROLES]
    if unknown:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Unknown roles: {', '.join(unknown)}",
        )

    await session.execute(delete(user_roles).where(user_roles.c.user_id == uid))
    for role in roles:
        await session.execute(user_roles.insert().values(user_id=uid, role=role))

    await session.commit()
    await session.refresh(user)
    return UserResponse(
        id=str(user.id),
        email=user.email,
        display_name=user.display_name,
        avatar_url=user.avatar_url,
        is_verified=user.is_verified,
        is_active=user.is_active,
        mfa_enabled=user.mfa_enabled,
        roles=await fetch_user_roles(session, user.id),
        created_at=user.created_at,
    )
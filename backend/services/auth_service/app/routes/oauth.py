"""OAuth routes for social login."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
import httpx

from kazana_shared.security.jwt import TokenService

from ..config import get_settings
from ..dependencies import get_session, get_token_service
from ..models import OAuthAccountModel, UserModel
from ..schemas import OAuthLogin, OAuthURL, TokenResponse

router = APIRouter()
settings = get_settings()


@router.get("/google/url", response_model=OAuthURL)
async def google_oauth_url() -> OAuthURL:
    if not settings.OAUTH_GOOGLE_CLIENT_ID:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="Google OAuth is not configured",
        )
    import secrets
    state = secrets.token_urlsafe(32)
    url = (
        f"https://accounts.google.com/o/oauth2/v2/auth"
        f"?client_id={settings.OAUTH_GOOGLE_CLIENT_ID}"
        f"&redirect_uri={settings.OAUTH_GOOGLE_CLIENT_ID}"
        f"&response_type=code"
        f"&scope=openid%20email%20profile"
        f"&state={state}"
    )
    return OAuthURL(url=url)


@router.post("/google/callback", response_model=TokenResponse)
async def google_oauth_callback(
    oauth_data: OAuthLogin,
    request: Request,
    session: AsyncSession = Depends(get_session),
    token_service: TokenService = Depends(get_token_service),
) -> TokenResponse:
    if not settings.OAUTH_GOOGLE_CLIENT_ID:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="Google OAuth is not configured",
        )

    async with httpx.AsyncClient() as client:
        token_response = await client.post(
            "https://oauth2.googleapis.com/token",
            data={
                "code": oauth_data.code,
                "client_id": settings.OAUTH_GOOGLE_CLIENT_ID,
                "client_secret": settings.OAUTH_GOOGLE_CLIENT_SECRET,
                "redirect_uri": oauth_data.redirect_uri,
                "grant_type": "authorization_code",
            },
        )
        if token_response.status_code != 200:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to exchange authorization code",
            )
        tokens = token_response.json()

        userinfo_response = await client.get(
            "https://www.googleapis.com/oauth2/v2/userinfo",
            headers={"Authorization": f"Bearer {tokens['access_token']}"},
        )
        if userinfo_response.status_code != 200:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to get user info",
            )
        userinfo = userinfo_response.json()

    google_id = userinfo["id"]
    email = userinfo.get("email", "")
    name = userinfo.get("name", "")
    avatar = userinfo.get("picture", "")

    result = await session.execute(
        select(OAuthAccountModel).where(
            OAuthAccountModel.provider == "google",
            OAuthAccountModel.provider_user_id == google_id,
        )
    )
    existing_account = result.scalar_one_or_none()

    if existing_account:
        user = existing_account.user
    else:
        existing_user = None
        if email:
            result = await session.execute(
                select(UserModel).where(UserModel.email == email)
            )
            existing_user = result.scalar_one_or_none()

        if existing_user:
            user = existing_user
        else:
            user = UserModel(
                email=email,
                display_name=name,
                avatar_url=avatar,
                is_verified=True,
            )
            session.add(user)
            await session.flush()

        oauth_account = OAuthAccountModel(
            user_id=user.id,
            provider="google",
            provider_user_id=google_id,
            provider_email=email,
            access_token=tokens["access_token"],
            refresh_token=tokens.get("refresh_token"),
        )
        session.add(oauth_account)

    access_token = token_service.create_access_token(
        subject=str(user.id),
        extra_claims={"email": user.email, "role": "student"},
    )
    refresh_token = token_service.create_refresh_token(subject=str(user.id))

    from datetime import datetime, timedelta
    from ..models import SessionModel
    session_obj = SessionModel(
        user_id=user.id,
        refresh_token=refresh_token,
        user_agent=request.headers.get("user-agent"),
        ip_address=request.client.host if request.client else None,
        expires_at=datetime.utcnow() + timedelta(days=7),
    )
    session.add(session_obj)
    await session.commit()

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=token_service._config.access_token_expire_minutes * 60,
    )


@router.get("/linkedin/url", response_model=OAuthURL)
async def linkedin_oauth_url() -> OAuthURL:
    if not settings.OAUTH_LINKEDIN_CLIENT_ID:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="LinkedIn OAuth is not configured",
        )
    import secrets
    state = secrets.token_urlsafe(32)
    url = (
        f"https://www.linkedin.com/oauth/v2/authorization"
        f"?client_id={settings.OAUTH_LINKEDIN_CLIENT_ID}"
        f"&redirect_uri={settings.OAUTH_LINKEDIN_CLIENT_ID}"
        f"&response_type=code"
        f"&scope=openid%20email%20profile"
        f"&state={state}"
    )
    return OAuthURL(url=url)


@router.get("/github/url", response_model=OAuthURL)
async def github_oauth_url() -> OAuthURL:
    if not settings.OAUTH_GITHUB_CLIENT_ID:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="GitHub OAuth is not configured",
        )
    import secrets
    state = secrets.token_urlsafe(32)
    url = (
        f"https://github.com/login/oauth/authorize"
        f"?client_id={settings.OAUTH_GITHUB_CLIENT_ID}"
        f"&redirect_uri={settings.OAUTH_GITHUB_CLIENT_ID}"
        f"&scope=read:user%20user:email"
        f"&state={state}"
    )
    return OAuthURL(url=url)
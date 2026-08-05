"""OAuth routes for social login.

Security measures:
- PKCE-style server-side `state` parameter validated (login CSRF prevention)
- Fixed redirect_uri allowlist (no open redirect)
- Rate limiting on the callback (token exchange)
- Provider email_verified verification where available
- OAuth access tokens stored in the DB are never returned to the client
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
import httpx

from kazana_shared.security.jwt import TokenService
from kazana_shared.security.ratelimit import RateLimiter

from ..config import get_settings
from ..dependencies import get_rate_limiter, get_session, get_token_service
from ..models import OAuthAccountModel, SessionModel, UserModel
from ..oauth_state import get_oauth_state_store
from ..schemas import OAuthLogin, OAuthURL, TokenResponse

router = APIRouter()
settings = get_settings()

REFRESH_COOKIE = "kazana_refresh"

# Fixed callback URLs - never derive from client-supplied redirect_uri.
CALLBACK_URLS = {
    "google": f"https://api.kazana.app/api/v1/auth/oauth/google/callback",
    "linkedin": "https://api.kazana.app/api/v1/auth/oauth/linkedin/callback",
    "github": "https://api.kazana.app/api/v1/auth/oauth/github/callback",
}


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


async def _enforce_rate_limit(
    limiter: RateLimiter, request: Request, scope: str, requests: int, window: int
) -> None:
    allowed, retry_after = await limiter.check(
        scope, _client_ip(request), requests=requests, window_seconds=window
    )
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many requests. Please try again later.",
            headers={"Retry-After": str(retry_after or 1)},
        )


def _auth_url(provider: str, client_id: str, scopes: str, base_url: str) -> str:
    if not client_id:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail=f"{provider} OAuth is not configured",
        )
    from urllib.parse import urlencode

    state = get_oauth_state_store().create(provider)
    params = urlencode(
        {
            "client_id": client_id,
            "redirect_uri": CALLBACK_URLS[provider],
            "response_type": "code",
            "scope": scopes,
            "state": state,
            "prompt": "select_account",
        }
    )
    return f"{base_url}?{params}"


@router.get("/google/url", response_model=OAuthURL)
async def google_oauth_url() -> OAuthURL:
    return OAuthURL(
        url=_auth_url(
            "google",
            settings.OAUTH_GOOGLE_CLIENT_ID,
            "openid email profile",
            "https://accounts.google.com/o/oauth2/v2/auth",
        )
    )


@router.get("/linkedin/url", response_model=OAuthURL)
async def linkedin_oauth_url() -> OAuthURL:
    return OAuthURL(
        url=_auth_url(
            "linkedin",
            settings.OAUTH_LINKEDIN_CLIENT_ID,
            "openid email profile",
            "https://www.linkedin.com/oauth/v2/authorization",
        )
    )


@router.get("/github/url", response_model=OAuthURL)
async def github_oauth_url() -> OAuthURL:
    return OAuthURL(
        url=_auth_url(
            "github",
            settings.OAUTH_GITHUB_CLIENT_ID,
            "read:user user:email",
            "https://github.com/login/oauth/authorize",
        )
    )


@router.post("/{provider}/callback", response_model=TokenResponse)
async def oauth_callback(
    provider: str,
    oauth_data: OAuthLogin,
    request: Request,
    response: Response,
    session: AsyncSession = Depends(get_session),
    token_service: TokenService = Depends(get_token_service),
    limiter: RateLimiter = Depends(get_rate_limiter),
) -> TokenResponse:
    await _enforce_rate_limit(
        limiter,
        request,
        "oauth",
        settings.RATE_LIMIT_OAUTH_REQUESTS,
        settings.RATE_LIMIT_OAUTH_WINDOW_SECONDS,
    )

    if provider not in CALLBACK_URLS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported OAuth provider",
        )

    # Validate the state parameter (login CSRF defense).
    if not get_oauth_state_store().consume(oauth_data.state, provider):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired OAuth state",
        )

    # The redirect_uri the provider calls back to MUST match our allowlist.
    if oauth_data.redirect_uri != CALLBACK_URLS[provider]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid redirect URI",
        )

    provider_meta = {
        "google": {
            "client_id": settings.OAUTH_GOOGLE_CLIENT_ID,
            "client_secret": settings.OAUTH_GOOGLE_CLIENT_SECRET,
            "token_url": "https://oauth2.googleapis.com/token",
            "userinfo_url": "https://www.googleapis.com/oauth2/v2/userinfo",
            "id_field": "id",
        },
        "linkedin": {
            "client_id": settings.OAUTH_LINKEDIN_CLIENT_ID,
            "client_secret": settings.OAUTH_LINKEDIN_CLIENT_SECRET,
            "token_url": "https://www.linkedin.com/oauth/v2/accessToken",
            "userinfo_url": "https://api.linkedin.com/v2/userinfo",
            "id_field": "sub",
        },
        "github": {
            "client_id": settings.OAUTH_GITHUB_CLIENT_ID,
            "client_secret": settings.OAUTH_GITHUB_CLIENT_SECRET,
            "token_url": "https://github.com/login/oauth/access_token",
            "userinfo_url": "https://api.github.com/user",
            "id_field": "id",
        },
    }
    meta = provider_meta[provider]
    if not meta["client_id"]:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail=f"{provider} OAuth is not configured",
        )

    async with httpx.AsyncClient(timeout=10.0) as client:
        token_response = await client.post(
            meta["token_url"],
            data={
                "code": oauth_data.code,
                "client_id": meta["client_id"],
                "client_secret": meta["client_secret"],
                "redirect_uri": CALLBACK_URLS[provider],
                "grant_type": "authorization_code",
            },
            headers={"Accept": "application/json"},
        )
        if token_response.status_code != 200:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to exchange authorization code",
            )
        tokens = token_response.json()

        userinfo_response = await client.get(
            meta["userinfo_url"],
            headers={"Authorization": f"Bearer {tokens['access_token']}"},
        )
        if userinfo_response.status_code != 200:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to get user info",
            )
        userinfo = userinfo_response.json()

    provider_user_id = str(userinfo.get(meta["id_field"], ""))
    if not provider_user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provider returned no user id",
        )

    email = (userinfo.get("email") or "").lower()
    if email and userinfo.get("email_verified") is False:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provider email is not verified",
        )

    result = await session.execute(
        select(OAuthAccountModel).where(
            OAuthAccountModel.provider == provider,
            OAuthAccountModel.provider_user_id == provider_user_id,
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
                email=email or f"{provider_user_id}@oauth.{provider}.kazana.local",
                display_name=userinfo.get("name"),
                avatar_url=userinfo.get("picture"),
                is_verified=True,
            )
            session.add(user)
            await session.flush()

        oauth_account = OAuthAccountModel(
            user_id=user.id,
            provider=provider,
            provider_user_id=provider_user_id,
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
    jti = token_service.get_jti(refresh_token)

    session_obj = SessionModel(
        user_id=user.id,
        refresh_token=refresh_token,
        jti=jti,
        user_agent=request.headers.get("user-agent"),
        ip_address=_client_ip(request),
        expires_at=datetime.now(timezone.utc) + timedelta(days=7),
    )
    session.add(session_obj)
    await session.commit()

    response.set_cookie(
        key=REFRESH_COOKIE,
        value=refresh_token,
        max_age=settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS * 86400,
        httponly=True,
        secure=settings.ENVIRONMENT == "production",
        samesite="lax",
        path="/",
    )

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )

"""Auth routes for user registration and authentication.

Security measures implemented:
- Per-IP rate limiting on register / login / refresh / reset
- Argon2id password hashing (via shared kernel)
- Per-account lockout after repeated failures
- Optional TOTP MFA challenge
- Email verification tokens
- Password reset tokens
- Refresh token rotation with family-wide reuse (theft) detection
- Audit logging of every security event
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from kazana_shared.security.jwt import TokenService
from kazana_shared.security.password import (
    hash_password,
    password_needs_rehash,
    verify_password,
)
from kazana_shared.security.password_policy import (
    check_breached_password_hibp,
)
from kazana_shared.security.ratelimit import RateLimiter
from kazana_shared.security.totp import generate_totp_secret, otpauth_uri, verify_totp
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import get_settings
from ..dependencies import (
    assign_default_roles,
    current_user_uuid,
    fetch_user_roles,
    get_current_user,
    get_rate_limiter,
    get_session,
    get_token_service,
)
from ..models import AuditLogModel, SessionModel, UserModel
from ..schemas import (
    EmailVerification,
    MFALogin,
    MFASetupResponse,
    PasswordChange,
    PasswordReset,
    PasswordResetRequest,
    TokenRefresh,
    TokenResponse,
    UserCreate,
    UserLogin,
    UserResponse,
)

router = APIRouter()
settings = get_settings()

# Precomputed hash used to equalize response time for unknown users,
# reducing the user-enumeration timing signal without per-request hashing cost.
_DUMMY_HASH = hash_password("kazana-dummy-timing-equalizer-9f3b1c")

REFRESH_COOKIE = "kazana_refresh"


def _set_refresh_cookie(response: Response, refresh_token: str) -> None:
    response.set_cookie(
        key=REFRESH_COOKIE,
        value=refresh_token,
        max_age=settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS * 86400,
        httponly=True,
        secure=settings.ENVIRONMENT == "production",
        samesite="lax",
        path="/",
    )


def _clear_refresh_cookie(response: Response) -> None:
    response.delete_cookie(REFRESH_COOKIE, path="/")


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


async def _write_audit(
    session: AsyncSession,
    user_id: str | None,
    action: str,
    request: Request,
    resource_id: str | None = None,
    details: str | None = None,
) -> None:
    if user_id:
        try:
            parsed_user_id = uuid.UUID(user_id)
        except ValueError:
            parsed_user_id = None
    else:
        parsed_user_id = None
    audit = AuditLogModel(
        user_id=parsed_user_id,
        action=action,
        resource_type="user",
        resource_id=resource_id or (str(user_id) if user_id else None),
        details=details,
        ip_address=_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    session.add(audit)


async def _enforce_rate_limit(
    limiter: RateLimiter,
    request: Request,
    scope: str,
    requests: int,
    window: int,
) -> None:
    ip = _client_ip(request)
    allowed, retry_after = await limiter.check(
        scope, ip, requests=requests, window_seconds=window
    )
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many requests. Please try again later.",
            headers={"Retry-After": str(retry_after or 1)},
        )


async def _issue_tokens(
    session: AsyncSession,
    user: UserModel,
    request: Request,
    token_service: TokenService,
) -> TokenResponse:
    access_token = token_service.create_access_token(
        subject=str(user.id),
        extra_claims={"email": user.email, "role": (await fetch_user_roles(session, user.id))[0]},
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
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(
    user_data: UserCreate,
    request: Request,
    session: AsyncSession = Depends(get_session),
    limiter: RateLimiter = Depends(get_rate_limiter),
) -> UserResponse:
    await _enforce_rate_limit(
        limiter,
        request,
        "register",
        settings.RATE_LIMIT_REGISTER_REQUESTS,
        settings.RATE_LIMIT_REGISTER_WINDOW_SECONDS,
    )

    existing = await session.execute(
        select(UserModel).where(UserModel.email == user_data.email)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )

    if settings.BREACH_CHECK_ENABLED:
        breached = await check_breached_password_hibp(user_data.password)
        if breached:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="This password appears in known data breaches.",
            )

    user = UserModel(
        email=user_data.email,
        hashed_password=hash_password(user_data.password),
        display_name=user_data.display_name,
    )
    if settings.EMAIL_VERIFICATION_REQUIRED:
        from kazana_shared.security.password import generate_reset_code

        user.email_verification_token = generate_reset_code(32)
        user.email_verification_expires_at = datetime.now(timezone.utc) + timedelta(
            hours=settings.EMAIL_VERIFICATION_TOKEN_EXPIRE_HOURS
        )

    session.add(user)
    await session.flush()

    await assign_default_roles(session, user)

    await _write_audit(session, str(user.id), "user.registered", request)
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


@router.post("/login", response_model=TokenResponse)
async def login(
    credentials: UserLogin,
    request: Request,
    response: Response,
    session: AsyncSession = Depends(get_session),
    token_service: TokenService = Depends(get_token_service),
    limiter: RateLimiter = Depends(get_rate_limiter),
) -> TokenResponse:
    await _enforce_rate_limit(
        limiter,
        request,
        "login",
        settings.RATE_LIMIT_LOGIN_REQUESTS,
        settings.RATE_LIMIT_LOGIN_WINDOW_SECONDS,
    )

    result = await session.execute(
        select(UserModel).where(UserModel.email == credentials.email)
    )
    user = result.scalar_one_or_none()

    if not user or not user.hashed_password:
        # Burn equal work to reduce user enumeration timing signal.
        verify_password(credentials.password, _DUMMY_HASH)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if user.locked_until and user.locked_until > datetime.now(timezone.utc):
        await _write_audit(session, str(user.id), "login.blocked.locked", request)
        await session.commit()
        raise HTTPException(
            status_code=status.HTTP_423_LOCKED,
            detail="Account is temporarily locked. Try again later.",
        )

    if not verify_password(credentials.password, user.hashed_password):
        user.failed_login_attempts += 1
        if user.failed_login_attempts >= settings.MAX_FAILED_LOGIN_ATTEMPTS:
            user.locked_until = datetime.now(timezone.utc) + timedelta(
                minutes=settings.ACCOUNT_LOCKOUT_MINUTES
            )
            await _write_audit(
                session,
                str(user.id),
                "login.failed.locked",
                request,
                details="account locked",
            )
        else:
            await _write_audit(
                session,
                str(user.id),
                "login.failed",
                request,
                details=f"attempt {user.failed_login_attempts}",
            )
        await session.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    # Rehash passwords whose parameters predate the current policy.
    if password_needs_rehash(user.hashed_password):
        user.hashed_password = hash_password(credentials.password)

    user.failed_login_attempts = 0
    user.locked_until = None
    user.last_login_at = datetime.now(timezone.utc)

    if user.mfa_enabled:
        # Do NOT issue tokens yet; require the second factor.
        await session.commit()
        return TokenResponse(
            access_token="",
            refresh_token="",
            expires_in=0,
            mfa_required=True,
        )

    tokens = await _issue_tokens(session, user, request, token_service)
    await _write_audit(session, str(user.id), "user.login", request)
    await session.commit()
    _set_refresh_cookie(response, tokens.refresh_token)

    return tokens


@router.post("/mfa/login", response_model=TokenResponse)
async def mfa_login(
    mfa_data: MFALogin,
    request: Request,
    response: Response,
    session: AsyncSession = Depends(get_session),
    token_service: TokenService = Depends(get_token_service),
    limiter: RateLimiter = Depends(get_rate_limiter),
) -> TokenResponse:
    await _enforce_rate_limit(
        limiter,
        request,
        "login",
        settings.RATE_LIMIT_LOGIN_REQUESTS,
        settings.RATE_LIMIT_LOGIN_WINDOW_SECONDS,
    )
    result = await session.execute(
        select(UserModel).where(UserModel.email == mfa_data.email)
    )
    user = result.scalar_one_or_none()
    if not user or not user.hashed_password:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    if not user.mfa_enabled or not user.totp_secret:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="MFA is not enabled for this account",
        )
    if not verify_password(mfa_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    if not verify_totp(user.totp_secret, mfa_data.mfa_code):
        await _write_audit(session, str(user.id), "login.mfa.failed", request)
        await session.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid verification code",
        )

    user.last_login_at = datetime.now(timezone.utc)
    tokens = await _issue_tokens(session, user, request, token_service)
    await _write_audit(session, str(user.id), "user.login.mfa", request)
    await session.commit()
    _set_refresh_cookie(response, tokens.refresh_token)
    return tokens


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    token_data: TokenRefresh | None = None,
    request: Request = None,
    response: Response = None,
    session: AsyncSession = Depends(get_session),
    token_service: TokenService = Depends(get_token_service),
    limiter: RateLimiter = Depends(get_rate_limiter),
) -> TokenResponse:
    await _enforce_rate_limit(
        limiter,
        request,
        "refresh",
        settings.RATE_LIMIT_LOGIN_REQUESTS,
        settings.RATE_LIMIT_LOGIN_WINDOW_SECONDS,
    )

    # Prefer the refresh token from the request body; fall back to the
    # HttpOnly cookie (used by the browser SPA).
    refresh_token_value = token_data.refresh_token if token_data else None
    if not refresh_token_value:
        refresh_token_value = request.cookies.get("kazana_refresh")

    if not refresh_token_value:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing refresh token",
        )

    try:
        payload = token_service.verify_token(refresh_token_value)
        if not token_service.is_refresh_token(refresh_token_value):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token type",
            )
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
        )

    result = await session.execute(
        select(SessionModel).where(
            SessionModel.refresh_token == refresh_token_value,
            SessionModel.is_valid == True,
        )
    )
    session_obj = result.scalar_one_or_none()
    if not session_obj:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expired or revoked",
        )

    # Rotate. If the presented token is not the latest in its family, an
    # attacker may be replaying a stolen token -> revoke the whole family.
    family_result = await session.execute(
        select(SessionModel).where(SessionModel.family_id == session_obj.family_id)
    )
    family_sessions = family_result.scalars().all()
    if family_sessions and session_obj.id != family_sessions[-1].id:
        await _write_audit(
            session,
            str(session_obj.user_id),
            "refresh.token_reuse_detected",
            request,
            details="rotating family revoked",
        )
        for s in family_sessions:
            s.is_valid = False
            s.revoked_at = datetime.now(timezone.utc)
        await session.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expired or revoked",
        )

    user_id = payload.get("sub")
    roles = await fetch_user_roles(session, user_id)
    access_token = token_service.create_access_token(
        subject=user_id,
        extra_claims={"role": roles[0]},
    )
    new_refresh_token = token_service.create_refresh_token(subject=user_id)
    new_jti = token_service.get_jti(new_refresh_token)

    session_obj.refresh_token = new_refresh_token
    session_obj.jti = new_jti
    session_obj.expires_at = datetime.now(timezone.utc) + timedelta(days=7)
    await session.commit()
    _set_refresh_cookie(response, new_refresh_token)

    return TokenResponse(
        access_token=access_token,
        refresh_token=new_refresh_token,
        expires_in=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


@router.post("/logout")
async def logout(
    token_data: TokenRefresh | None = None,
    request: Request = None,
    response: Response = None,
    session: AsyncSession = Depends(get_session),
    current_user: dict = Depends(get_current_user),
) -> dict:
    # Revoke the user's session(s). When a refresh token is provided, revoke
    # just that session; otherwise revoke all of the user's sessions.
    if token_data and token_data.refresh_token:
        result = await session.execute(
            select(SessionModel).where(
                SessionModel.refresh_token == token_data.refresh_token,
                SessionModel.user_id == current_user_uuid(current_user),
            )
        )
        session_obj = result.scalar_one_or_none()
        if session_obj:
            session_obj.is_valid = False
            session_obj.revoked_at = datetime.now(timezone.utc)
    else:
        now = datetime.now(timezone.utc)
        result = await session.execute(
            update(SessionModel)
            .where(
                SessionModel.user_id == current_user_uuid(current_user),
                SessionModel.is_valid == True,
            )
            .values(is_valid=False, revoked_at=now)
        )
    await _write_audit(
        session,
        current_user.get("sub"),
        "user.logout",
        request,
    )
    await session.commit()
    _clear_refresh_cookie(response)

    return {"message": "Successfully logged out"}


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> UserResponse:
    result = await session.execute(
        select(UserModel).where(UserModel.id == current_user_uuid(current_user))
    )
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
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


@router.post("/change-password")
async def change_password(
    password_data: PasswordChange,
    request: Request,
    session: AsyncSession = Depends(get_session),
    current_user: dict = Depends(get_current_user),
) -> dict:
    result = await session.execute(
        select(UserModel).where(UserModel.id == current_user_uuid(current_user))
    )
    user = result.scalar_one_or_none()
    if not user or not user.hashed_password:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    if not verify_password(password_data.current_password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )

    user.hashed_password = hash_password(password_data.new_password)
    # Invalidate all other active sessions (defense against session theft).
    now = datetime.now(timezone.utc)
    await session.execute(
        update(SessionModel)
        .where(SessionModel.user_id == user.id, SessionModel.is_valid == True)
        .values(is_valid=False, revoked_at=now)
    )
    await _write_audit(session, str(user.id), "password.changed", request)
    await session.commit()

    return {"message": "Password changed successfully"}


@router.post("/email/verify")
async def verify_email(
    verification: EmailVerification,
    request: Request,
    session: AsyncSession = Depends(get_session),
    limiter: RateLimiter = Depends(get_rate_limiter),
) -> dict:
    await _enforce_rate_limit(
        limiter,
        request,
        "verify",
        settings.RATE_LIMIT_RESET_REQUESTS,
        settings.RATE_LIMIT_RESET_WINDOW_SECONDS,
    )
    result = await session.execute(
        select(UserModel).where(
            UserModel.email_verification_token == verification.token
        )
    )
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid verification token",
        )
    if (
        user.email_verification_expires_at
        and user.email_verification_expires_at < datetime.now(timezone.utc)
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Verification token expired",
        )

    user.is_verified = True
    user.email_verified_at = datetime.now(timezone.utc)
    user.email_verification_token = None
    user.email_verification_expires_at = None
    await _write_audit(session, str(user.id), "email.verified", request)
    await session.commit()
    return {"message": "Email verified successfully"}


@router.post("/password/reset/request")
async def request_password_reset(
    reset_data: PasswordResetRequest,
    request: Request,
    session: AsyncSession = Depends(get_session),
    limiter: RateLimiter = Depends(get_rate_limiter),
) -> dict:
    await _enforce_rate_limit(
        limiter,
        request,
        "reset",
        settings.RATE_LIMIT_RESET_REQUESTS,
        settings.RATE_LIMIT_RESET_WINDOW_SECONDS,
    )
    from kazana_shared.security.password import generate_reset_code

    result = await session.execute(
        select(UserModel).where(UserModel.email == reset_data.email)
    )
    user = result.scalar_one_or_none()
    if not user:
        # Do not reveal whether the account exists.
        return {"message": "If that email is registered, a reset link was sent."}

    user.password_reset_token = generate_reset_code(32)
    user.password_reset_expires_at = datetime.now(timezone.utc) + timedelta(hours=1)
    await _write_audit(
        session,
        str(user.id),
        "password.reset_requested",
        request,
    )
    await session.commit()
    return {"message": "If that email is registered, a reset link was sent."}


@router.post("/password/reset/confirm")
async def confirm_password_reset(
    reset_data: PasswordReset,
    request: Request,
    session: AsyncSession = Depends(get_session),
    limiter: RateLimiter = Depends(get_rate_limiter),
) -> dict:
    await _enforce_rate_limit(
        limiter,
        request,
        "reset",
        settings.RATE_LIMIT_RESET_REQUESTS,
        settings.RATE_LIMIT_RESET_WINDOW_SECONDS,
    )
    result = await session.execute(
        select(UserModel).where(
            UserModel.password_reset_token == reset_data.token
        )
    )
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token",
        )
    if (
        user.password_reset_expires_at
        and user.password_reset_expires_at < datetime.now(timezone.utc)
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token",
        )

    if settings.BREACH_CHECK_ENABLED:
        breached = await check_breached_password_hibp(reset_data.new_password)
        if breached:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="This password appears in known data breaches.",
            )

    user.hashed_password = hash_password(reset_data.new_password)
    user.password_reset_token = None
    user.password_reset_expires_at = None
    # Invalidate all sessions after a password reset.
    now = datetime.now(timezone.utc)
    await session.execute(
        update(SessionModel)
        .where(SessionModel.user_id == user.id, SessionModel.is_valid == True)
        .values(is_valid=False, revoked_at=now)
    )
    await _write_audit(session, str(user.id), "password.reset", request)
    await session.commit()
    return {"message": "Password reset successfully"}


@router.post("/mfa/setup", response_model=MFASetupResponse)
async def setup_mfa(
    request: Request,
    session: AsyncSession = Depends(get_session),
    current_user: dict = Depends(get_current_user),
) -> MFASetupResponse:
    result = await session.execute(
        select(UserModel).where(UserModel.id == current_user_uuid(current_user))
    )
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    secret = generate_totp_secret()
    user.totp_secret = secret
    user.mfa_method = "totp"
    await _write_audit(session, str(user.id), "mfa.setup_initiated", request)
    await session.commit()
    return MFASetupResponse(
        secret=secret,
        otpauth_url=otpauth_uri(secret, user.email),
    )


@router.post("/mfa/confirm")
async def confirm_mfa(
    mfa_data: MFALogin,
    request: Request,
    session: AsyncSession = Depends(get_session),
    current_user: dict = Depends(get_current_user),
) -> dict:
    result = await session.execute(
        select(UserModel).where(UserModel.id == current_user_uuid(current_user))
    )
    user = result.scalar_one_or_none()
    if not user or not user.totp_secret:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    if not verify_totp(user.totp_secret, mfa_data.mfa_code):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid verification code",
        )
    user.mfa_enabled = True
    await _write_audit(session, str(user.id), "mfa.enabled", request)
    await session.commit()
    return {"message": "MFA enabled successfully"}

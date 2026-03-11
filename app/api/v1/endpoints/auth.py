"""
Authentication API
Login, MFA, Token Refresh, Logout, Session Management, /me endpoint
"""

from datetime import datetime, timezone
from typing import Annotated

import structlog
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import (
    AccountLockedError,
    AuthenticationError,
    MFARequiredError,
)
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    generate_totp_secret,
    get_totp_uri,
    hash_password,
    is_token_blacklisted,
    blacklist_token,
    verify_password,
    verify_totp,
    generate_api_key,
    generate_secure_token,
)
from app.db.session import get_db
from app.db.redis import get_redis
from app.schemas.schemas import (
    LoginRequest,
    MFASetupResponse,
    MFAVerifyRequest,
    RefreshRequest,
    TokenResponse,
    UserResponse,
)
from app.services.audit_service import AuditService
from app.services.user_service import UserService
from app.api.v1.deps import get_current_user, require_mfa, CurrentUser

log = structlog.get_logger(__name__)

router = APIRouter(prefix="/auth", tags=["Authentication"])

MAX_FAILED_ATTEMPTS = 5
LOCKOUT_DURATION_MINUTES = 30


@router.post("/login", response_model=TokenResponse, status_code=status.HTTP_200_OK)
async def login(
    request: Request,
    credentials: LoginRequest,
    db: AsyncSession = Depends(get_db),
    redis=Depends(get_redis),
):
    """Authenticate with email + password. Returns JWT access + refresh tokens."""
    user_service = UserService(db)
    audit_service = AuditService(db)

    client_ip = (
        request.headers.get("X-Forwarded-For", "").split(",")[0].strip()
        or (request.client.host if request.client else "unknown")
    )

    ip_key = f"login:attempts:{client_ip}"
    ip_attempts = await redis.incr(ip_key)
    if ip_attempts == 1:
        await redis.expire(ip_key, 900)

    if ip_attempts > MAX_FAILED_ATTEMPTS * 3:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many login attempts from this IP. Try again later.",
        )

    user = await user_service.get_by_email(credentials.email)

    if not user:
        hash_password("dummy_comparison_to_prevent_timing_attack")
        raise AuthenticationError("Invalid credentials")

    if user.locked_until and user.locked_until > datetime.now(timezone.utc):
        raise AccountLockedError(
            f"Account locked until {user.locked_until.isoformat()}."
        )

    if not verify_password(credentials.password, user.hashed_password):
        new_count = user.failed_login_count + 1
        locked_until = None
        if new_count >= MAX_FAILED_ATTEMPTS:
            from datetime import timedelta
            locked_until = datetime.now(timezone.utc) + timedelta(minutes=LOCKOUT_DURATION_MINUTES)
        await user_service.update_failed_login(user.id, failed_count=new_count, locked_until=locked_until)
        raise AuthenticationError("Invalid credentials")

    if settings.MFA_REQUIRED and user.mfa_enabled:
        if not credentials.mfa_code:
            raise MFARequiredError("MFA code required")
        if not verify_totp(user.mfa_secret, credentials.mfa_code):
            raise AuthenticationError("Invalid MFA code")

    mfa_verified = user.mfa_enabled and bool(credentials.mfa_code)
    roles = await user_service.get_user_roles(user.id)
    role_names = [r.role.name for r in roles]

    access_token = create_access_token(
        subject=str(user.id),
        tenant_id=str(user.tenant_id),
        roles=role_names,
        mfa_verified=mfa_verified,
    )
    refresh_token = create_refresh_token(
        subject=str(user.id),
        tenant_id=str(user.tenant_id),
    )

    await user_service.update_successful_login(
        user.id, ip=client_ip, user_agent=request.headers.get("User-Agent"),
    )

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        mfa_required=settings.MFA_REQUIRED and not user.mfa_enabled,
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    request: Request,
    body: RefreshRequest,
    db: AsyncSession = Depends(get_db),
    redis=Depends(get_redis),
):
    """Exchange a refresh token for a new access + refresh token pair."""
    try:
        payload = decode_token(body.refresh_token)
    except Exception:
        raise AuthenticationError("Invalid refresh token")

    if payload.get("token_type") != "refresh":
        raise AuthenticationError("Invalid token type")

    jti = payload.get("jti")
    if await is_token_blacklisted(redis, jti):
        user_service = UserService(db)
        await user_service.revoke_all_sessions(payload.get("sub"))
        raise AuthenticationError("Refresh token reuse detected. All sessions revoked.")

    remaining = payload.get("exp", 0) - int(__import__("time").time())
    await blacklist_token(redis, jti, max(remaining, 1))

    user_service = UserService(db)
    user = await user_service.get_by_id(payload["sub"])
    if not user or user.status != "active":
        raise AuthenticationError("User not found or inactive")

    roles = await user_service.get_user_roles(user.id)
    role_names = [r.role.name for r in roles]

    new_access = create_access_token(
        subject=str(user.id),
        tenant_id=str(user.tenant_id),
        roles=role_names,
        mfa_verified=payload.get("mfa_verified", False),
    )
    new_refresh = create_refresh_token(
        subject=str(user.id),
        tenant_id=str(user.tenant_id),
    )

    return TokenResponse(
        access_token=new_access,
        refresh_token=new_refresh,
        token_type="bearer",
        expires_in=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    current_user: CurrentUser = Depends(get_current_user),
    redis=Depends(get_redis),
    db: AsyncSession = Depends(get_db),
):
    """Revoke current session."""
    if current_user.jti:
        await blacklist_token(redis, current_user.jti, settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60)
    audit_service = AuditService(db)
    await audit_service.log(
        event_type="auth.logout",
        action="User logout",
        outcome="success",
        actor=current_user.email,
        tenant_id=str(current_user.tenant_id),
        resource_id=str(current_user.id),
    )


@router.post("/mfa/setup", response_model=MFASetupResponse)
async def setup_mfa(
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Initiate TOTP MFA setup."""
    secret = generate_totp_secret()
    qr_uri = get_totp_uri(secret, current_user.email)
    backup_codes = [generate_secure_token(8) for _ in range(10)]

    user_service = UserService(db)
    await user_service.save_mfa_setup(
        user_id=current_user.id,
        totp_secret=secret,
        backup_codes=backup_codes,
    )
    return MFASetupResponse(secret=secret, qr_uri=qr_uri, backup_codes=backup_codes)


@router.post("/mfa/verify", status_code=status.HTTP_200_OK)
async def verify_mfa_setup(
    body: MFAVerifyRequest,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Confirm TOTP code to activate MFA."""
    user_service = UserService(db)
    user = await user_service.get_by_id(str(current_user.id))
    if not verify_totp(user.mfa_secret, body.code):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid TOTP code")
    await user_service.activate_mfa(current_user.id)
    return {"message": "MFA successfully activated"}


@router.get("/sessions", status_code=status.HTTP_200_OK)
async def list_sessions(
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user_service = UserService(db)
    sessions = await user_service.get_active_sessions(current_user.id)
    return {"sessions": [{"id": str(s.id), "created_at": str(s.created_at)} for s in sessions]}


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_session(
    session_id: str,
    current_user: CurrentUser = Depends(get_current_user),
    redis=Depends(get_redis),
    db: AsyncSession = Depends(get_db),
):
    user_service = UserService(db)
    await user_service.revoke_session(current_user.id, session_id, redis)


# ── /auth/me — Current User Profile ────────────────────────────────────────
from app.schemas.schemas import UserResponse

@router.get("/me", response_model=UserResponse, status_code=status.HTTP_200_OK)
async def get_current_user_profile(
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Return the authenticated user's profile.
    Called by frontend after login to populate the user context.
    """
    user_service = UserService(db)
    user = await user_service.get_by_id(str(current_user.id))
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    roles = await user_service.get_user_roles(user.id)
    role_names = [r.role.name for r in roles] if roles else []
    name_parts = (user.full_name or "Platform Admin").split(" ", 1)
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "first_name": name_parts[0],
        "last_name": name_parts[1] if len(name_parts) > 1 else "",
        "status": str(user.status.value) if hasattr(user.status, "value") else str(user.status),
        "mfa_enabled": user.mfa_enabled,
        "last_login_at": user.last_login_at,
        "created_at": user.created_at,
        "roles": role_names,
    }

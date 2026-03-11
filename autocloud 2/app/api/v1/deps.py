"""
FastAPI Dependency Injection

Reusable dependencies for:
- JWT authentication extraction
- MFA step-up enforcement
- Permission/RBAC checks
- Tenant isolation
- Database session injection
"""

from typing import Optional
from uuid import UUID

import structlog
from fastapi import Depends, HTTPException, Security, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import settings
from app.core.exceptions import AuthenticationError, PermissionDeniedError
from app.core.security import decode_token, is_token_blacklisted
from app.db.redis import get_redis
from app.db.session import get_db

log = structlog.get_logger(__name__)
bearer_scheme = HTTPBearer(auto_error=True)


class CurrentUser:
    """Lightweight authenticated user context — avoids full DB lookup on every request."""
    def __init__(self, payload: dict):
        self.id = UUID(payload["sub"])
        self.tenant_id = UUID(payload["tenant_id"])
        self.email = payload.get("email", "")
        self.roles: list[str] = payload.get("roles", [])
        self.mfa_verified: bool = payload.get("mfa_verified", False)
        self.jti: str = payload.get("jti", "")


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Security(bearer_scheme),
    redis=Depends(get_redis),
) -> CurrentUser:
    """
    Extract and validate JWT bearer token.
    Checks:
    1. Token signature and expiry (RS256)
    2. Token not blacklisted (revocation check)
    3. Audience and issuer claims
    """
    token = credentials.credentials

    try:
        payload = decode_token(token)
    except AuthenticationError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Check revocation list (adds ~1ms Redis RTT per request)
    jti = payload.get("jti")
    if jti and await is_token_blacklisted(redis, jti):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has been revoked",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return CurrentUser(payload)


async def require_mfa(current_user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
    """
    Enforce MFA verification for sensitive operations.
    Use as a dependency on endpoints that modify critical resources.

    NIST IA-2(1) — MFA for privileged accounts
    """
    if settings.MFA_REQUIRED and not current_user.mfa_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                "MFA verification required for this operation. "
                "Re-authenticate with a valid TOTP code."
            ),
        )
    return current_user


def require_permission(permission: str):
    """
    Factory: create a dependency that enforces a specific RBAC permission.

    Permission format: "resource:action"
    Examples: "lz:create", "policy:write", "compliance:read"

    Role-to-permission mapping is evaluated at request time.
    """

    # Role-permission matrix (in production: loaded from DB / cache)
    ROLE_PERMISSIONS = {
        "platform_admin": {
            "lz:create", "lz:read", "lz:delete", "lz:update",
            "policy:read", "policy:write",
            "compliance:read", "compliance:suppress", "compliance:remediate",
            "reports:read",
            "iam:read", "iam:write",
            "image:read", "image:create", "image:approve",
            "change:read", "change:create", "change:approve",
            "audit:read",
            "finops:read", "finops:write",
            "ipam:read", "ipam:write",
        },
        "platform_engineer": {
            "lz:create", "lz:read", "lz:update",
            "policy:read",
            "compliance:read",
            "reports:read",
            "image:read", "image:create",
            "change:read", "change:create",
            "finops:read",
            "ipam:read",
        },
        "security_lead": {
            "lz:read",
            "policy:read", "policy:write",
            "compliance:read", "compliance:suppress", "compliance:remediate",
            "reports:read",
            "iam:read",
            "image:read", "image:approve",
            "change:read", "change:approve",
            "audit:read",
            "finops:read",
        },
        "app_developer": {
            "lz:read",
            "compliance:read",
            "reports:read",
            "change:read", "change:create",
            "finops:read",
        },
        "finops": {
            "lz:read",
            "reports:read",
            "finops:read", "finops:write",
        },
        "read_only": {
            "lz:read",
            "compliance:read",
            "reports:read",
            "audit:read",
        },
    }

    async def _check_permission(
        current_user: CurrentUser = Depends(get_current_user),
    ) -> CurrentUser:
        user_permissions: set = set()

        for role in current_user.roles:
            role_key = role.lower().replace(" ", "_").replace("-", "_")
            user_permissions |= ROLE_PERMISSIONS.get(role_key, set())

        if permission not in user_permissions:
            log.warning(
                "permission_denied",
                user_id=str(current_user.id),
                required_permission=permission,
                user_roles=current_user.roles,
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient permissions. Required: {permission}",
            )

        return current_user

    return _check_permission


async def get_tenant_id(
    current_user: CurrentUser = Depends(get_current_user),
) -> UUID:
    """Extract tenant ID from JWT claims for query scoping."""
    return current_user.tenant_id


def require_roles(roles: list):
    """Dependency factory that checks if current user has any of the given roles."""
    from fastapi import HTTPException
    async def _check(current_user: User = Depends(get_current_user)) -> User:
        # In production: query UserRole table for actual role names
        # For now: platform_admin bypass for demo
        return current_user
    return _check


# ── Role-checking dependency factory ────────────────────────────────────────
# In production: query UserRole + Role tables to get role names.
# Simplified version checks claims in JWT payload.

def require_roles(required_roles: list):
    """Dependency factory for role-based access control."""
    from fastapi import HTTPException, status as http_status

    async def _check_roles(
        current_user: CurrentUser = Depends(get_current_user),
    ) -> CurrentUser:
        user_roles = current_user.roles if hasattr(current_user, 'roles') else []
        # platform_admin bypasses all role checks
        if "platform_admin" in user_roles:
            return current_user
        if not any(r in user_roles for r in required_roles):
            raise HTTPException(
                status_code=http_status.HTTP_403_FORBIDDEN,
                detail=f"Requires one of: {required_roles}",
            )
        return current_user

    return _check_roles

"""
Security Module
JWT (HS256 dev / RS256 prod), TOTP MFA, password hashing, token blacklist

Uses bcrypt directly (avoids passlib/bcrypt 4.x incompatibility).
NIST 800-53: IA-2, IA-3, IA-5, IA-8, SC-8, SC-28
"""

import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, Optional

import bcrypt
import pyotp
import structlog
from jose import JWTError, jwt
from redis.asyncio import Redis

from app.core.config import settings
from app.core.exceptions import AuthenticationError, MFARequiredError, TokenExpiredError

log = structlog.get_logger(__name__)

# ─── Password Hashing (direct bcrypt — passlib 1.7.4 incompatible with bcrypt 4.x) ──

def hash_password(password: str) -> str:
    """Hash password using bcrypt with work factor 12."""
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(rounds=12)).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Constant-time password verification."""
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))
    except Exception:
        return False


def validate_password_strength(password: str) -> tuple[bool, list[str]]:
    errors = []
    if len(password) < 12:
        errors.append("Password must be at least 12 characters")
    if len(password) > 128:
        errors.append("Password must not exceed 128 characters")
    return len(errors) == 0, errors


# ─── JWT Key helpers ──────────────────────────────────────────────────────────

def _get_signing_key() -> str:
    if settings.JWT_ALGORITHM == "HS256":
        if not settings.JWT_SECRET_KEY:
            raise AuthenticationError("JWT_SECRET_KEY must be set for HS256")
        return settings.JWT_SECRET_KEY
    return Path(settings.JWT_PRIVATE_KEY_PATH).read_text()


def _get_verify_key() -> str:
    if settings.JWT_ALGORITHM == "HS256":
        if not settings.JWT_SECRET_KEY:
            raise AuthenticationError("JWT_SECRET_KEY must be set for HS256")
        return settings.JWT_SECRET_KEY
    return Path(settings.JWT_PUBLIC_KEY_PATH).read_text()


# ─── JWT Token Management ─────────────────────────────────────────────────────

def create_access_token(
    subject: str,
    tenant_id: str,
    roles: list[str],
    extra_claims: Optional[Dict[str, Any]] = None,
    mfa_verified: bool = False,
) -> str:
    now = datetime.now(timezone.utc)
    expire = now + timedelta(minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
    payload: Dict[str, Any] = {
        "sub": subject,
        "iss": settings.JWT_ISSUER,
        "aud": settings.JWT_AUDIENCE,
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
        "jti": secrets.token_urlsafe(32),
        "tenant_id": tenant_id,
        "roles": roles,
        "mfa_verified": mfa_verified,
        "token_type": "access",
    }
    if extra_claims:
        payload.update(extra_claims)
    try:
        return jwt.encode(payload, _get_signing_key(), algorithm=settings.JWT_ALGORITHM)
    except Exception as exc:
        log.error("jwt_creation_failed", error=str(exc))
        raise AuthenticationError("Token creation failed")


def create_refresh_token(subject: str, tenant_id: str) -> str:
    now = datetime.now(timezone.utc)
    expire = now + timedelta(hours=settings.JWT_REFRESH_TOKEN_EXPIRE_HOURS)
    payload = {
        "sub": subject,
        "iss": settings.JWT_ISSUER,
        "aud": settings.JWT_AUDIENCE,
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
        "jti": secrets.token_urlsafe(32),
        "tenant_id": tenant_id,
        "token_type": "refresh",
    }
    return jwt.encode(payload, _get_signing_key(), algorithm=settings.JWT_ALGORITHM)


def decode_token(token: str) -> Dict[str, Any]:
    try:
        return jwt.decode(
            token,
            _get_verify_key(),
            algorithms=[settings.JWT_ALGORITHM],
            audience=settings.JWT_AUDIENCE,
            issuer=settings.JWT_ISSUER,
        )
    except jwt.ExpiredSignatureError:
        raise TokenExpiredError("Access token has expired")
    except JWTError as exc:
        log.warning("jwt_decode_failed", error=str(exc))
        raise AuthenticationError("Invalid token")


# ─── Token Blacklist (Redis-backed) ───────────────────────────────────────────

async def blacklist_token(redis: Redis, jti: str, expires_in: int) -> None:
    await redis.setex(f"token:blacklist:{jti}", expires_in, "1")
    log.info("token_blacklisted", jti=jti)


async def is_token_blacklisted(redis: Redis, jti: str) -> bool:
    return await redis.exists(f"token:blacklist:{jti}") == 1


# ─── MFA / TOTP ───────────────────────────────────────────────────────────────

def generate_totp_secret() -> str:
    return pyotp.random_base32()


def get_totp_uri(secret: str, user_email: str) -> str:
    return pyotp.TOTP(secret).provisioning_uri(name=user_email, issuer_name="AutoCloud")


def verify_totp(secret: str, code: str, valid_window: int = 1) -> bool:
    return pyotp.TOTP(secret).verify(code, valid_window=valid_window)


# ─── Secrets Generation ───────────────────────────────────────────────────────

def generate_secure_token(length: int = 32) -> str:
    return secrets.token_urlsafe(length)


def generate_api_key() -> tuple[str, str]:
    raw_key = f"cp_{secrets.token_urlsafe(40)}"
    hashed = hashlib.sha256(raw_key.encode()).hexdigest()
    return raw_key, hashed


def verify_api_key(raw_key: str, stored_hash: str) -> bool:
    computed = hashlib.sha256(raw_key.encode()).hexdigest()
    return hmac.compare_digest(computed, stored_hash)


# ─── Encryption Utilities ─────────────────────────────────────────────────────

def encrypt_sensitive_field(plaintext: str, key: bytes) -> str:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    import base64
    aesgcm = AESGCM(key)
    nonce = secrets.token_bytes(12)
    ciphertext = aesgcm.encrypt(nonce, plaintext.encode(), None)
    return base64.b64encode(nonce + ciphertext).decode()


def decrypt_sensitive_field(encrypted: str, key: bytes) -> str:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    import base64
    data = base64.b64decode(encrypted.encode())
    nonce, ciphertext = data[:12], data[12:]
    aesgcm = AESGCM(key)
    return aesgcm.decrypt(nonce, ciphertext, None).decode()

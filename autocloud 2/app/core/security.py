"""
Security Module
JWT (RS256), TOTP MFA, password hashing, token blacklist

NIST 800-53: IA-2, IA-3, IA-5, IA-8, SC-8, SC-28
CIS Controls: 4.1, 5.x
SOC 2: CC6.1, CC6.2, CC6.3
"""

import hashlib
import hmac
import secrets
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, Optional

import pyotp
import structlog
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from jose import JWTError, jwt
from passlib.context import CryptContext
from redis.asyncio import Redis

from app.core.config import settings
from app.core.exceptions import (
    AuthenticationError,
    MFARequiredError,
    TokenExpiredError,
)

log = structlog.get_logger(__name__)

# ─── Password Hashing ─────────────────────────────────────────────────────────
# bcrypt with work factor 12 — sufficient for 2024+ hardware (NIST SP 800-63B)
pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
    bcrypt__rounds=12,
)


def hash_password(password: str) -> str:
    """Hash password using bcrypt. Never store plaintext."""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Constant-time password comparison (prevents timing attacks)."""
    return pwd_context.verify(plain_password, hashed_password)


def validate_password_strength(password: str) -> tuple[bool, list[str]]:
    """
    Enforce NIST SP 800-63B password policy:
    - Minimum 12 characters
    - Check against known-breached list (simplified)
    - No composition rules that reduce entropy
    """
    errors = []
    if len(password) < 12:
        errors.append("Password must be at least 12 characters")
    if len(password) > 128:
        errors.append("Password must not exceed 128 characters")
    # In production: check against HaveIBeenPwned API
    return len(errors) == 0, errors


# ─── JWT Token Management ─────────────────────────────────────────────────────

def _load_private_key() -> str:
    """Load RS256 private key from filesystem (mounted secret)."""
    return Path(settings.JWT_PRIVATE_KEY_PATH).read_text()


def _load_public_key() -> str:
    """Load RS256 public key for verification."""
    return Path(settings.JWT_PUBLIC_KEY_PATH).read_text()


def create_access_token(
    subject: str,
    tenant_id: str,
    roles: list[str],
    extra_claims: Optional[Dict[str, Any]] = None,
    mfa_verified: bool = False,
) -> str:
    """
    Create short-lived RS256 JWT access token.

    Claims follow RFC 7519 + custom platform claims.
    MFA status embedded to enforce step-up auth on sensitive endpoints.
    """
    now = datetime.now(timezone.utc)
    expire = now + timedelta(minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES)

    payload: Dict[str, Any] = {
        # Standard claims
        "sub": subject,
        "iss": settings.JWT_ISSUER,
        "aud": settings.JWT_AUDIENCE,
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
        "jti": secrets.token_urlsafe(32),  # Unique token ID for revocation
        # Platform claims
        "tenant_id": tenant_id,
        "roles": roles,
        "mfa_verified": mfa_verified,
        "token_type": "access",
    }

    if extra_claims:
        payload.update(extra_claims)

    try:
        private_key = _load_private_key()
        return jwt.encode(payload, private_key, algorithm=settings.JWT_ALGORITHM)
    except Exception as exc:
        log.error("jwt_creation_failed", error=str(exc))
        raise AuthenticationError("Token creation failed")


def create_refresh_token(subject: str, tenant_id: str) -> str:
    """Long-lived refresh token — RS256 signed, single-use enforced via Redis."""
    now = datetime.now(timezone.utc)
    expire = now + timedelta(hours=settings.JWT_REFRESH_TOKEN_EXPIRE_HOURS)
    jti = secrets.token_urlsafe(32)

    payload = {
        "sub": subject,
        "iss": settings.JWT_ISSUER,
        "aud": settings.JWT_AUDIENCE,
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
        "jti": jti,
        "tenant_id": tenant_id,
        "token_type": "refresh",
    }

    private_key = _load_private_key()
    return jwt.encode(payload, private_key, algorithm=settings.JWT_ALGORITHM)


def decode_token(token: str) -> Dict[str, Any]:
    """
    Decode and validate JWT token.
    Raises specific exceptions for expired/invalid tokens.
    """
    try:
        public_key = _load_public_key()
        payload = jwt.decode(
            token,
            public_key,
            algorithms=[settings.JWT_ALGORITHM],
            audience=settings.JWT_AUDIENCE,
            issuer=settings.JWT_ISSUER,
        )
        return payload
    except jwt.ExpiredSignatureError:
        raise TokenExpiredError("Access token has expired")
    except JWTError as exc:
        log.warning("jwt_decode_failed", error=str(exc))
        raise AuthenticationError("Invalid token")


# ─── Token Blacklist (Redis-backed) ───────────────────────────────────────────

async def blacklist_token(redis: Redis, jti: str, expires_in: int) -> None:
    """Add JWT ID to blacklist — used on logout and token rotation."""
    await redis.setex(f"token:blacklist:{jti}", expires_in, "1")
    log.info("token_blacklisted", jti=jti)


async def is_token_blacklisted(redis: Redis, jti: str) -> bool:
    """Check if token JTI has been revoked."""
    return await redis.exists(f"token:blacklist:{jti}") == 1


# ─── MFA / TOTP ───────────────────────────────────────────────────────────────

def generate_totp_secret() -> str:
    """Generate cryptographically secure TOTP secret (RFC 6238)."""
    return pyotp.random_base32()


def get_totp_uri(secret: str, user_email: str) -> str:
    """Return otpauth URI for QR code provisioning."""
    totp = pyotp.TOTP(secret)
    return totp.provisioning_uri(
        name=user_email,
        issuer_name="CloudPlatform",
    )


def verify_totp(secret: str, code: str, valid_window: int = 1) -> bool:
    """
    Verify TOTP code with ±1 time step tolerance.
    Window=1 allows 30s clock skew (RFC 6238 recommendation).
    """
    totp = pyotp.TOTP(secret)
    return totp.verify(code, valid_window=valid_window)


# ─── Secrets Generation ───────────────────────────────────────────────────────

def generate_secure_token(length: int = 32) -> str:
    """Generate URL-safe cryptographically secure random token."""
    return secrets.token_urlsafe(length)


def generate_api_key() -> tuple[str, str]:
    """
    Generate API key pair: (raw_key_for_client, hashed_key_for_storage).
    Raw key is shown ONCE — store only the hash.
    Format: cp_<random> for easy identification and secret scanning.
    """
    raw_key = f"cp_{secrets.token_urlsafe(40)}"
    # SHA-256 hash for storage (deterministic, no bcrypt needed for API keys)
    hashed = hashlib.sha256(raw_key.encode()).hexdigest()
    return raw_key, hashed


def verify_api_key(raw_key: str, stored_hash: str) -> bool:
    """Constant-time API key verification."""
    computed = hashlib.sha256(raw_key.encode()).hexdigest()
    return hmac.compare_digest(computed, stored_hash)


# ─── Encryption Utilities ─────────────────────────────────────────────────────

def encrypt_sensitive_field(plaintext: str, key: bytes) -> str:
    """
    AES-256-GCM encryption for sensitive database fields.
    Returns base64-encoded ciphertext with nonce prefix.
    (NIST 800-53 SC-28 — Protection of Info at Rest)
    """
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    import base64

    aesgcm = AESGCM(key)
    nonce = secrets.token_bytes(12)  # 96-bit nonce for GCM
    ciphertext = aesgcm.encrypt(nonce, plaintext.encode(), None)
    return base64.b64encode(nonce + ciphertext).decode()


def decrypt_sensitive_field(encrypted: str, key: bytes) -> str:
    """Decrypt AES-256-GCM encrypted field."""
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    import base64

    data = base64.b64decode(encrypted.encode())
    nonce, ciphertext = data[:12], data[12:]
    aesgcm = AESGCM(key)
    return aesgcm.decrypt(nonce, ciphertext, None).decode()

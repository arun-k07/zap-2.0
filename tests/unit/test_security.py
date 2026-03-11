"""Unit tests — security module"""
import pytest
from app.core.security import (
    hash_password, verify_password, validate_password_strength,
    generate_api_key, verify_api_key, generate_totp_secret, verify_totp,
)

def test_password_hash_and_verify():
    password = "SecureP@ssw0rd123!"
    hashed = hash_password(password)
    assert hashed != password
    assert verify_password(password, hashed)
    assert not verify_password("wrongpassword", hashed)

def test_password_strength_valid():
    valid, errors = validate_password_strength("SecureP@ssw0rd123!")
    assert valid
    assert len(errors) == 0

def test_password_strength_too_short():
    valid, errors = validate_password_strength("short")
    assert not valid
    assert any("12 characters" in e for e in errors)

def test_api_key_generation_and_verification():
    raw_key, hashed = generate_api_key()
    assert raw_key.startswith("cp_")
    assert verify_api_key(raw_key, hashed)
    assert not verify_api_key("cp_wrongkey", hashed)

def test_totp_verification():
    secret = generate_totp_secret()
    import pyotp
    totp = pyotp.TOTP(secret)
    current_code = totp.now()
    assert verify_totp(secret, current_code)
    assert not verify_totp(secret, "000000")

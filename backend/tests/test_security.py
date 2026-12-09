"""Unit tests for password hashing, JWT tokens, and opaque token utilities."""

from __future__ import annotations

import uuid
from datetime import timedelta

import pytest

from app.core.security import (
    TokenValidationError,
    create_access_token,
    create_refresh_token_jwt,
    decode_token,
    generate_opaque_token,
    hash_opaque_token,
    hash_password,
    verify_password,
)


def test_password_hash_and_verify() -> None:
    raw = "StrongPass!2026"
    hashed = hash_password(raw)
    assert hashed != raw
    assert verify_password(raw, hashed) is True
    assert verify_password("WrongPass", hashed) is False


def test_access_token_roundtrip_and_type_enforcement() -> None:
    user_id = uuid.uuid4()
    token = create_access_token(user_id=user_id, role="shopper")
    payload = decode_token(token, expected_type="access")
    assert payload["sub"] == str(user_id)
    assert payload["role"] == "shopper"

    with pytest.raises(TokenValidationError):
        decode_token(token, expected_type="refresh")


def test_refresh_token_expired_raises() -> None:
    user_id = uuid.uuid4()
    token, _ = create_refresh_token_jwt(
        user_id=user_id,
        expires_delta=timedelta(seconds=-10),
    )
    with pytest.raises(TokenValidationError):
        decode_token(token, expected_type="refresh")


def test_opaque_token_hashing_is_deterministic() -> None:
    raw = generate_opaque_token()
    assert len(raw) > 20
    assert hash_opaque_token(raw) == hash_opaque_token(raw)
    assert hash_opaque_token(raw) != raw

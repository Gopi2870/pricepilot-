"""Authentication and user profile Pydantic v2 schemas."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class RegisterRequest(BaseModel):
    """Payload to register a new PricePilot shopper account."""

    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=120)


class LoginRequest(BaseModel):
    """Payload for email/password sign-in."""

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class RefreshTokenRequest(BaseModel):
    """Payload to exchange a refresh token for a new access/refresh pair."""

    refresh_token: str = Field(min_length=10)


class VerifyEmailRequest(BaseModel):
    """Payload to confirm an email verification token."""

    token: str = Field(min_length=10)


class PasswordResetRequest(BaseModel):
    """Payload to request a password reset link."""

    email: EmailStr


class PasswordResetConfirmRequest(BaseModel):
    """Payload to complete a password reset with a one-time token."""

    token: str = Field(min_length=10)
    new_password: str = Field(min_length=8, max_length=128)


class GoogleOAuthRequest(BaseModel):
    """Payload for Google OAuth sign-in using an ID token or authorization code."""

    id_token: str = Field(min_length=10)


class ProfileUpdateRequest(BaseModel):
    """Payload for updating the authenticated user's profile."""

    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    preferred_currency: str | None = Field(default=None, min_length=3, max_length=3)
    avatar_url: str | None = Field(default=None, max_length=512)


class UserOut(BaseModel):
    """Public representation of an authenticated user."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: EmailStr
    full_name: str
    avatar_url: str | None = None
    preferred_currency: str
    is_active: bool
    is_email_verified: bool
    role: str
    created_at: datetime


class AuthTokenResponse(BaseModel):
    """JWT access/refresh token pair returned on authentication."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserOut


class MessageResponse(BaseModel):
    """Human-friendly status message response."""

    message: str
    debug_token: str | None = None

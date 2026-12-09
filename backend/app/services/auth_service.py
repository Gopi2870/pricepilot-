"""Authentication, registration, verification, and session management service."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from fastapi import status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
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
from app.models.audit import AuditLog
from app.models.tracking import Wishlist
from app.models.user import User
from app.repositories.user_repository import RoleRepository, TokenRepository, UserRepository
from app.schemas.auth import AuthTokenResponse, MessageResponse, UserOut


class AuthError(Exception):
    """Domain exception carrying an HTTP status code and user-friendly message."""

    def __init__(self, message: str, status_code: int = status.HTTP_400_BAD_REQUEST) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def to_user_out(user: User) -> UserOut:
    """Convert a User ORM instance into a public UserOut schema."""
    return UserOut(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        avatar_url=user.avatar_url,
        preferred_currency=user.preferred_currency,
        is_active=user.is_active,
        is_email_verified=user.is_email_verified,
        role=user.role.name if user.role else "shopper",
        created_at=user.created_at,
    )


class AuthService:
    """Coordinates user registration, login, token rotation, and account recovery."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.roles = RoleRepository(session)
        self.users = UserRepository(session)
        self.tokens = TokenRepository(session)

    async def _audit(
        self,
        *,
        action: str,
        actor_id: uuid.UUID | None,
        entity_id: str | None = None,
        details: dict[str, object] | None = None,
    ) -> None:
        self.session.add(
            AuditLog(
                actor_id=actor_id,
                action=action,
                entity_type="user",
                entity_id=entity_id,
                details=details or {},
            )
        )
        await self.session.flush()

    async def _issue_token_pair(
        self,
        user: User,
        user_agent: str | None = None,
    ) -> AuthTokenResponse:
        role_name = user.role.name if user.role else "shopper"
        access_token = create_access_token(user_id=user.id, role=role_name)
        refresh_token, expires_at = create_refresh_token_jwt(user_id=user.id)
        await self.tokens.store_refresh_token(
            user_id=user.id,
            token_hash=hash_opaque_token(refresh_token),
            expires_at=expires_at,
            user_agent=user_agent,
        )
        await self.users.record_login(user)
        return AuthTokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            user=to_user_out(user),
        )

    async def register(
        self,
        *,
        email: str,
        password: str,
        full_name: str,
        user_agent: str | None = None,
    ) -> tuple[AuthTokenResponse, str]:
        """Register a new shopper account, create a default wishlist, and issue tokens."""
        existing = await self.users.get_by_email(email)
        if existing is not None:
            raise AuthError(
                "An account with that email address already exists. Try signing in instead.",
                status_code=status.HTTP_409_CONFLICT,
            )

        roles = await self.roles.ensure_default_roles()
        user = await self.users.create(
            email=email,
            full_name=full_name,
            role_id=roles["shopper"].id,
            password_hash=hash_password(password),
        )
        self.session.add(Wishlist(user_id=user.id, name="Saved Items", is_default=True))

        raw_verify_token = generate_opaque_token()
        await self.tokens.create_email_verification_token(
            user_id=user.id,
            token_hash=hash_opaque_token(raw_verify_token),
            expires_at=datetime.now(UTC) + timedelta(hours=24),
        )
        await self._audit(action="user.register", actor_id=user.id, entity_id=str(user.id))
        auth_response = await self._issue_token_pair(user, user_agent=user_agent)
        return auth_response, raw_verify_token

    async def login(
        self,
        *,
        email: str,
        password: str,
        user_agent: str | None = None,
    ) -> AuthTokenResponse:
        """Authenticate a user with email and password."""
        user = await self.users.get_by_email(email)
        if (
            user is None
            or not user.password_hash
            or not verify_password(password, user.password_hash)
        ):
            raise AuthError(
                "Those credentials didn't match our records. Please check your email and password.",
                status_code=status.HTTP_401_UNAUTHORIZED,
            )
        if not user.is_active:
            raise AuthError(
                "This account has been deactivated. Contact support for assistance.",
                status_code=status.HTTP_403_FORBIDDEN,
            )
        await self._audit(action="user.login", actor_id=user.id, entity_id=str(user.id))
        return await self._issue_token_pair(user, user_agent=user_agent)

    async def refresh(
        self,
        *,
        refresh_token: str,
        user_agent: str | None = None,
    ) -> AuthTokenResponse:
        """Rotate a valid refresh token and issue a fresh token pair."""
        try:
            payload = decode_token(refresh_token, expected_type="refresh")
            user_id = uuid.UUID(str(payload["sub"]))
        except (TokenValidationError, ValueError) as exc:
            raise AuthError(
                "Your refresh token is invalid or has expired. Please sign in again.",
                status_code=status.HTTP_401_UNAUTHORIZED,
            ) from exc

        token_hash = hash_opaque_token(refresh_token)
        stored = await self.tokens.get_active_refresh_token(token_hash)
        if stored is None:
            raise AuthError(
                "This session has already been signed out or expired.",
                status_code=status.HTTP_401_UNAUTHORIZED,
            )

        user = await self.users.get_by_id(user_id)
        if user is None or not user.is_active:
            raise AuthError(
                "Unable to refresh session for this account.",
                status_code=status.HTTP_401_UNAUTHORIZED,
            )

        await self.tokens.revoke_refresh_token(stored)
        return await self._issue_token_pair(user, user_agent=user_agent)

    async def logout(self, *, refresh_token: str, actor_id: uuid.UUID) -> MessageResponse:
        """Revoke the provided refresh token."""
        stored = await self.tokens.get_active_refresh_token(hash_opaque_token(refresh_token))
        if stored is not None:
            await self.tokens.revoke_refresh_token(stored)
        await self._audit(action="user.logout", actor_id=actor_id, entity_id=str(actor_id))
        return MessageResponse(message="You've been signed out safely.")

    async def verify_email(self, *, token: str) -> MessageResponse:
        """Verify a user's email address using a one-time verification token."""
        record = await self.tokens.consume_email_verification_token(hash_opaque_token(token))
        if record is None:
            raise AuthError(
                "That verification link is invalid or has expired.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        user = await self.users.get_by_id(record.user_id)
        if user is None:
            raise AuthError("Account not found.", status_code=status.HTTP_404_NOT_FOUND)
        await self.users.mark_email_verified(user)
        await self._audit(action="user.verify_email", actor_id=user.id, entity_id=str(user.id))
        return MessageResponse(message="Thanks! Your email address is now verified.")

    async def request_password_reset(self, *, email: str) -> MessageResponse:
        """Generate a one-time password reset token without leaking account existence."""
        settings = get_settings()
        user = await self.users.get_by_email(email)
        debug_token: str | None = None
        if user is not None:
            raw_token = generate_opaque_token()
            await self.tokens.create_password_reset_token(
                user_id=user.id,
                token_hash=hash_opaque_token(raw_token),
                expires_at=datetime.now(UTC) + timedelta(hours=2),
            )
            await self._audit(
                action="user.password_reset_request",
                actor_id=user.id,
                entity_id=str(user.id),
            )
            if settings.app_env != "production":
                debug_token = raw_token

        return MessageResponse(
            message="If an account matches that email, we've sent password reset instructions.",
            debug_token=debug_token,
        )

    async def confirm_password_reset(self, *, token: str, new_password: str) -> MessageResponse:
        """Reset a user's password using a valid one-time reset token."""
        record = await self.tokens.consume_password_reset_token(hash_opaque_token(token))
        if record is None:
            raise AuthError(
                "That password reset link is invalid or has expired.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        user = await self.users.get_by_id(record.user_id)
        if user is None:
            raise AuthError("Account not found.", status_code=status.HTTP_404_NOT_FOUND)
        await self.users.update_password(user, hash_password(new_password))
        await self._audit(
            action="user.password_reset_confirm",
            actor_id=user.id,
            entity_id=str(user.id),
        )
        return MessageResponse(message="All set! Your password has been updated.")

    async def update_profile(
        self,
        *,
        user: User,
        full_name: str | None = None,
        preferred_currency: str | None = None,
        avatar_url: str | None = None,
    ) -> UserOut:
        """Update editable profile fields for the authenticated user."""
        updated = await self.users.update_profile(
            user,
            full_name=full_name,
            preferred_currency=preferred_currency,
            avatar_url=avatar_url,
        )
        await self._audit(action="user.profile_update", actor_id=user.id, entity_id=str(user.id))
        return to_user_out(updated)

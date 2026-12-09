"""Repositories for User, Role, and authentication token persistence."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.user import (
    EmailVerificationToken,
    PasswordResetToken,
    RefreshToken,
    Role,
    User,
)

DEFAULT_ROLES: tuple[tuple[str, str], ...] = (
    ("shopper", "Standard PricePilot shopper"),
    ("premium", "PricePilot Pro subscriber"),
    ("admin", "Platform administrator"),
)


class RoleRepository:
    """Database operations for user roles."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_name(self, name: str) -> Role | None:
        stmt = select(Role).where(Role.name == name)
        return await self.session.scalar(stmt)

    async def ensure_default_roles(self) -> dict[str, Role]:
        """Ensure standard roles exist and return a mapping of name -> Role."""
        roles: dict[str, Role] = {}
        for name, description in DEFAULT_ROLES:
            role = await self.get_by_name(name)
            if role is None:
                role = Role(name=name, description=description)
                self.session.add(role)
                await self.session.flush()
            roles[name] = role
        return roles


class UserRepository:
    """Database operations for User entities."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, user_id: uuid.UUID) -> User | None:
        stmt = select(User).options(selectinload(User.role)).where(User.id == user_id)
        return await self.session.scalar(stmt)

    async def get_by_email(self, email: str) -> User | None:
        normalized = email.strip().lower()
        stmt = select(User).options(selectinload(User.role)).where(User.email == normalized)
        return await self.session.scalar(stmt)

    async def get_by_google_id(self, google_id: str) -> User | None:
        stmt = select(User).options(selectinload(User.role)).where(User.google_id == google_id)
        return await self.session.scalar(stmt)

    async def create(
        self,
        *,
        email: str,
        full_name: str,
        role_id: uuid.UUID,
        password_hash: str | None = None,
        google_id: str | None = None,
        is_email_verified: bool = False,
        avatar_url: str | None = None,
    ) -> User:
        user = User(
            email=email.strip().lower(),
            full_name=full_name.strip(),
            role_id=role_id,
            password_hash=password_hash,
            google_id=google_id,
            is_email_verified=is_email_verified,
            avatar_url=avatar_url,
        )
        self.session.add(user)
        await self.session.flush()
        loaded = await self.get_by_id(user.id)
        assert loaded is not None
        return loaded

    async def record_login(self, user: User) -> User:
        user.last_login_at = datetime.now(UTC)
        await self.session.flush()
        return user

    async def mark_email_verified(self, user: User) -> User:
        user.is_email_verified = True
        await self.session.flush()
        return user

    async def update_password(self, user: User, password_hash: str) -> User:
        user.password_hash = password_hash
        await self.session.flush()
        return user

    async def update_profile(
        self,
        user: User,
        *,
        full_name: str | None = None,
        preferred_currency: str | None = None,
        avatar_url: str | None = None,
    ) -> User:
        if full_name is not None:
            user.full_name = full_name.strip()
        if preferred_currency is not None:
            user.preferred_currency = preferred_currency.upper()
        if avatar_url is not None:
            user.avatar_url = avatar_url
        await self.session.flush()
        return user


class TokenRepository:
    """Database operations for refresh, verification, and password-reset tokens."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def store_refresh_token(
        self,
        *,
        user_id: uuid.UUID,
        token_hash: str,
        expires_at: datetime,
        user_agent: str | None = None,
    ) -> RefreshToken:
        record = RefreshToken(
            user_id=user_id,
            token_hash=token_hash,
            expires_at=expires_at,
            user_agent=user_agent,
        )
        self.session.add(record)
        await self.session.flush()
        return record

    async def get_active_refresh_token(self, token_hash: str) -> RefreshToken | None:
        now = datetime.now(UTC)
        stmt = select(RefreshToken).where(
            RefreshToken.token_hash == token_hash,
            RefreshToken.revoked_at.is_(None),
            RefreshToken.expires_at > now,
        )
        return await self.session.scalar(stmt)

    async def revoke_refresh_token(self, token: RefreshToken) -> None:
        token.revoked_at = datetime.now(UTC)
        await self.session.flush()

    async def create_email_verification_token(
        self,
        *,
        user_id: uuid.UUID,
        token_hash: str,
        expires_at: datetime,
    ) -> EmailVerificationToken:
        record = EmailVerificationToken(
            user_id=user_id,
            token_hash=token_hash,
            expires_at=expires_at,
        )
        self.session.add(record)
        await self.session.flush()
        return record

    async def consume_email_verification_token(
        self, token_hash: str
    ) -> EmailVerificationToken | None:
        now = datetime.now(UTC)
        stmt = select(EmailVerificationToken).where(
            EmailVerificationToken.token_hash == token_hash,
            EmailVerificationToken.consumed_at.is_(None),
            EmailVerificationToken.expires_at > now,
        )
        record = await self.session.scalar(stmt)
        if record is None:
            return None
        record.consumed_at = now
        await self.session.flush()
        return record

    async def create_password_reset_token(
        self,
        *,
        user_id: uuid.UUID,
        token_hash: str,
        expires_at: datetime,
    ) -> PasswordResetToken:
        record = PasswordResetToken(
            user_id=user_id,
            token_hash=token_hash,
            expires_at=expires_at,
        )
        self.session.add(record)
        await self.session.flush()
        return record

    async def consume_password_reset_token(self, token_hash: str) -> PasswordResetToken | None:
        now = datetime.now(UTC)
        stmt = select(PasswordResetToken).where(
            PasswordResetToken.token_hash == token_hash,
            PasswordResetToken.consumed_at.is_(None),
            PasswordResetToken.expires_at > now,
        )
        record = await self.session.scalar(stmt)
        if record is None:
            return None
        record.consumed_at = now
        await self.session.flush()
        return record

"""Integration tests for RoleRepository, UserRepository, and TokenRepository."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.security import generate_opaque_token, hash_opaque_token, hash_password
from app.db.base import Base
from app.repositories.user_repository import RoleRepository, TokenRepository, UserRepository


@pytest.fixture
async def session() -> AsyncSession:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as db:
        yield db

    await engine.dispose()


async def test_ensure_default_roles_is_idempotent(session: AsyncSession) -> None:
    role_repo = RoleRepository(session)
    first = await role_repo.ensure_default_roles()
    second = await role_repo.ensure_default_roles()
    assert set(first.keys()) == {"shopper", "premium", "admin"}
    assert first["shopper"].id == second["shopper"].id


async def test_user_and_token_lifecycle(session: AsyncSession) -> None:
    roles = await RoleRepository(session).ensure_default_roles()
    user_repo = UserRepository(session)
    token_repo = TokenRepository(session)

    user = await user_repo.create(
        email="Shopper@Example.com",
        full_name="Jordan Lee",
        role_id=roles["shopper"].id,
        password_hash=hash_password("Secret123!"),
    )
    assert user.email == "shopper@example.com"
    assert user.is_email_verified is False

    raw_verify = generate_opaque_token()
    await token_repo.create_email_verification_token(
        user_id=user.id,
        token_hash=hash_opaque_token(raw_verify),
        expires_at=datetime.now(UTC) + timedelta(hours=24),
    )
    consumed = await token_repo.consume_email_verification_token(hash_opaque_token(raw_verify))
    assert consumed is not None
    assert consumed.user_id == user.id
    # Re-consuming the same token must return None
    assert await token_repo.consume_email_verification_token(hash_opaque_token(raw_verify)) is None

    await user_repo.mark_email_verified(user)
    assert user.is_email_verified is True

    raw_refresh = generate_opaque_token()
    refresh_record = await token_repo.store_refresh_token(
        user_id=user.id,
        token_hash=hash_opaque_token(raw_refresh),
        expires_at=datetime.now(UTC) + timedelta(days=7),
        user_agent="pytest",
    )
    active = await token_repo.get_active_refresh_token(hash_opaque_token(raw_refresh))
    assert active is not None
    await token_repo.revoke_refresh_token(refresh_record)
    assert await token_repo.get_active_refresh_token(hash_opaque_token(raw_refresh)) is None

"""Tests for Phase 19 PR #65: subscription lifecycle state machine."""

from __future__ import annotations

from decimal import Decimal

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.security import hash_password
from app.db.base import Base
from app.models.user import User
from app.repositories.user_repository import RoleRepository
from app.services.monetization.lifecycle import (
    LifecycleTransitionError,
    SubscriptionLifecycleService,
)


async def test_subscription_lifecycle_trial_activate_past_due_cancel() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as session:
        roles = await RoleRepository(session).ensure_default_roles()
        user = User(
            email="billing@pricepilot.io",
            full_name="Billing User",
            password_hash=hash_password("StrongPass123!"),
            role_id=roles["shopper"].id,
        )
        session.add(user)
        await session.flush()

        svc = SubscriptionLifecycleService(session)
        sub = await svc.start_trial(user, plan_tier="pro", trial_days=7)
        assert sub.status == "trialing"

        sub, payment = await svc.activate_or_renew(
            sub, plan_tier="pro", amount=Decimal("9.99"), provider_payment_id="pi_123"
        )
        assert sub.status == "active"
        assert payment.status == "succeeded"

        sub = await svc.mark_past_due(sub)
        assert sub.status == "past_due"

        sub = await svc.cancel_subscription(sub, immediate=True)
        assert sub.status == "canceled"
        assert sub.plan_tier == "free"

        with pytest.raises(LifecycleTransitionError):
            await svc.mark_past_due(sub)

    await engine.dispose()

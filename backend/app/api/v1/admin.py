"""Protected administration and system analytics endpoints."""

from __future__ import annotations

import uuid
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import require_roles
from app.db.session import get_db_session
from app.models.audit import AuditLog
from app.models.catalog import Product
from app.models.commerce import AffiliateConversion, Payment
from app.models.intelligence import AIModelVersion
from app.models.retail import Store
from app.models.tracking import PriceAlert
from app.models.user import User
from app.repositories.user_repository import RoleRepository
from app.schemas.admin import (
    AdminModelVersionOut,
    AdminOverviewOut,
    AdminStoreOut,
    AdminStoreUpdate,
    AdminUserOut,
    AdminUserUpdate,
    AuditLogOut,
)

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/overview", response_model=AdminOverviewOut)
async def get_admin_overview(
    _admin: Annotated[User, Depends(require_roles("admin"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> AdminOverviewOut:
    """Return high-level platform metrics for users, catalog, AI models, and revenue."""
    total_users = int(await session.scalar(select(func.count()).select_from(User)) or 0)
    active_users = int(
        await session.scalar(select(func.count()).select_from(User).where(User.is_active.is_(True)))
        or 0
    )
    total_products = int(await session.scalar(select(func.count()).select_from(Product)) or 0)
    total_stores = int(await session.scalar(select(func.count()).select_from(Store)) or 0)
    active_alerts = int(
        await session.scalar(
            select(func.count()).select_from(PriceAlert).where(PriceAlert.is_active.is_(True))
        )
        or 0
    )
    ai_models = int(await session.scalar(select(func.count()).select_from(AIModelVersion)) or 0)
    sub_rev = await session.scalar(
        select(func.sum(Payment.amount)).where(Payment.status == "succeeded")
    ) or Decimal("0.00")
    aff_comm = (
        await session.scalar(select(func.sum(AffiliateConversion.commission_amount)))
        or Decimal("0.00")
    )

    return AdminOverviewOut(
        total_users=total_users,
        active_users=active_users,
        total_products=total_products,
        total_stores=total_stores,
        active_alerts=active_alerts,
        ai_model_versions=ai_models,
        subscription_revenue=Decimal(sub_rev).quantize(Decimal("0.01")),
        affiliate_commission=Decimal(aff_comm).quantize(Decimal("0.01")),
    )


@router.get("/users", response_model=list[AdminUserOut])
async def list_users(
    _admin: Annotated[User, Depends(require_roles("admin"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[AdminUserOut]:
    """List registered users and their assigned roles."""
    rows = (
        await session.scalars(
            select(User).options(selectinload(User.role)).order_by(User.created_at.desc())
        )
    ).all()
    return [
        AdminUserOut(
            id=u.id,
            email=u.email,
            full_name=u.full_name,
            role=u.role.name if u.role else "shopper",
            is_active=u.is_active,
            is_email_verified=u.is_email_verified,
            created_at=u.created_at,
        )
        for u in rows
    ]


@router.patch("/users/{user_id}", response_model=AdminUserOut)
async def update_user(
    user_id: uuid.UUID,
    payload: AdminUserUpdate,
    admin: Annotated[User, Depends(require_roles("admin"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> AdminUserOut:
    """Update a user's active status or role."""
    user = await session.scalar(
        select(User).options(selectinload(User.role)).where(User.id == user_id)
    )
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    if payload.is_active is not None:
        user.is_active = payload.is_active
    if payload.role is not None:
        roles = await RoleRepository(session).ensure_default_roles()
        if payload.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid role name.",
            )
        user.role_id = roles[payload.role].id
        user.role = roles[payload.role]

    session.add(
        AuditLog(
            actor_id=admin.id,
            action="admin.user_update",
            entity_type="user",
            entity_id=str(user.id),
            details={"is_active": user.is_active, "role": user.role.name if user.role else ""},
        )
    )
    await session.flush()
    return AdminUserOut(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=user.role.name if user.role else "shopper",
        is_active=user.is_active,
        is_email_verified=user.is_email_verified,
        created_at=user.created_at,
    )


@router.get("/stores", response_model=list[AdminStoreOut])
async def list_stores(
    _admin: Annotated[User, Depends(require_roles("admin"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[AdminStoreOut]:
    """List connected retail stores and provider keys."""
    rows = (await session.scalars(select(Store).order_by(Store.name))).all()
    return [
        AdminStoreOut(
            id=s.id,
            name=s.name,
            slug=s.slug,
            domain=s.domain,
            provider_key=s.provider_key,
            is_active=s.is_active,
            trust_score=s.trust_score,
        )
        for s in rows
    ]


@router.patch("/stores/{store_id}", response_model=AdminStoreOut)
async def update_store(
    store_id: uuid.UUID,
    payload: AdminStoreUpdate,
    admin: Annotated[User, Depends(require_roles("admin"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> AdminStoreOut:
    """Enable or pause a retail store feed."""
    store = await session.scalar(select(Store).where(Store.id == store_id))
    if store is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Store not found.")
    store.is_active = payload.is_active
    session.add(
        AuditLog(
            actor_id=admin.id,
            action="admin.store_update",
            entity_type="store",
            entity_id=str(store.id),
            details={"is_active": store.is_active},
        )
    )
    await session.flush()
    return AdminStoreOut(
        id=store.id,
        name=store.name,
        slug=store.slug,
        domain=store.domain,
        provider_key=store.provider_key,
        is_active=store.is_active,
        trust_score=store.trust_score,
    )


@router.get("/models", response_model=list[AdminModelVersionOut])
async def list_ai_models(
    _admin: Annotated[User, Depends(require_roles("admin"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[AdminModelVersionOut]:
    """List registered AI/ML model versions and evaluation metrics."""
    rows = (
        await session.scalars(select(AIModelVersion).order_by(AIModelVersion.trained_at.desc()))
    ).all()
    return [
        AdminModelVersionOut(
            id=m.id,
            model_name=m.model_name,
            version=m.version,
            algorithm=m.algorithm,
            metrics=m.metrics,
            is_active=m.is_active,
            trained_at=m.trained_at,
        )
        for m in rows
    ]


@router.get("/audit-logs", response_model=list[AuditLogOut])
async def list_audit_logs(
    _admin: Annotated[User, Depends(require_roles("admin"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[AuditLogOut]:
    """List recent security and administrative audit events."""
    rows = (
        await session.scalars(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(100))
    ).all()
    return [
        AuditLogOut(
            id=a.id,
            actor_id=a.actor_id,
            action=a.action,
            entity_type=a.entity_type,
            entity_id=a.entity_id,
            details=a.details,
            created_at=a.created_at,
        )
        for a in rows
    ]

"""Conversational AI shopping assistant and hybrid recommendation endpoints."""

from __future__ import annotations

import uuid
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from pricepilot_ai import CandidateProduct, recommend_products
from pricepilot_ai.shopping_agent.memory import ConversationMemoryStore
from pricepilot_ai.shopping_agent.orchestrator import run_conversational_agent
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_optional_user
from app.db.session import get_db_session
from app.models.catalog import Product, Variant
from app.models.intelligence import Recommendation
from app.models.retail import ProductMapping
from app.models.user import User
from app.schemas.assistant import (
    AssistantChatRequest,
    AssistantChatResponse,
    ProductCitationOut,
    RecommendationOut,
)

router = APIRouter(prefix="/assistant", tags=["assistant"])
_memory_store = ConversationMemoryStore(max_sessions=500)


async def _load_candidates(session: AsyncSession) -> list[CandidateProduct]:
    stmt = (
        select(Product)
        .where(Product.is_active.is_(True))
        .options(
            selectinload(Product.brand),
            selectinload(Product.category),
            selectinload(Product.variants)
            .selectinload(Variant.mappings)
            .selectinload(ProductMapping.current_price),
        )
    )
    products = (await session.scalars(stmt)).all()
    candidates: list[CandidateProduct] = []

    for product in products:
        prices: list[Decimal] = []
        discounts: list[float] = []
        for variant in product.variants:
            for mapping in variant.mappings:
                cp = mapping.current_price
                if cp is not None and cp.in_stock:
                    total = cp.price + cp.shipping_cost
                    prices.append(total)
                    if cp.original_price and cp.original_price > cp.price:
                        pct = float(((cp.original_price - cp.price) / cp.original_price) * 100)
                        discounts.append(pct)
        if not prices:
            continue

        candidates.append(
            CandidateProduct(
                product_id=str(product.id),
                slug=product.slug,
                title=product.title,
                brand=product.brand.name if product.brand else "",
                category=product.category.name if product.category else "",
                price=min(prices),
                discount_percent=max(discounts) if discounts else 0.0,
                popularity_score=0.65,
                specs=product.specs,
            )
        )
    return candidates


@router.get("/recommendations", response_model=list[RecommendationOut])
async def get_recommendations(
    session: Annotated[AsyncSession, Depends(get_db_session)],
    current_user: Annotated[User | None, Depends(get_optional_user)],
    q: str | None = None,
    max_budget: Annotated[Decimal | None, Query(gt=0)] = None,
    limit: Annotated[int, Query(ge=1, le=20)] = 5,
) -> list[RecommendationOut]:
    """Return personalized, budget-aware hybrid product recommendations."""
    candidates = await _load_candidates(session)
    recs = recommend_products(
        candidates,
        query=q,
        max_budget=max_budget,
        limit=limit,
    )

    for rec in recs:
        session.add(
            Recommendation(
                user_id=current_user.id if current_user else None,
                product_id=uuid.UUID(rec.product_id),
                strategy=rec.strategy,
                score=Decimal(str(rec.score)),
                reason=rec.reason,
            )
        )
    await session.flush()

    return [
        RecommendationOut(
            product_id=r.product_id,
            slug=r.slug,
            title=r.title,
            price=r.price,
            score=r.score,
            strategy=r.strategy,
            reason=r.reason,
        )
        for r in recs
    ]


@router.post("/chat", response_model=AssistantChatResponse)
async def chat_with_assistant(
    payload: AssistantChatRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> AssistantChatResponse:
    """Answer a natural-language shopping question with multi-turn context and citations."""
    candidates = await _load_candidates(session)
    result = run_conversational_agent(
        payload.message,
        candidates,
        session_id=payload.session_id,
        memory_store=_memory_store,
    )
    resp = result.response
    return AssistantChatResponse(
        session_id=resp.session_id,
        message=resp.message,
        parsed_budget=resp.parsed_budget,
        intent=resp.intent,
        recommendations=[
            RecommendationOut(
                product_id=r.product_id,
                slug=r.slug,
                title=r.title,
                price=r.price,
                score=r.score,
                strategy=r.strategy,
                reason=r.reason,
            )
            for r in resp.recommendations
        ],
        citations=[
            ProductCitationOut(
                product_id=c.product_id,
                slug=c.slug,
                title=c.title,
                price=c.price,
                store_name=c.store_name,
                reason=c.reason,
            )
            for c in resp.citations
        ],
        follow_up_prompts=resp.follow_up_prompts,
        comparison_summary=result.comparison_summary,
        grounded=resp.grounded,
    )

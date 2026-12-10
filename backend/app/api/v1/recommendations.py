"""Production hybrid recommendation, bundle optimization, and feedback endpoints."""

from __future__ import annotations

from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from pricepilot_ai.recommendations.budget_optimizer import optimize_budget_bundle
from pricepilot_ai.recommendations.collaborative import ItemCollaborativeModel
from pricepilot_ai.recommendations.feedback import FeedbackCollector, FeedbackSignal
from pricepilot_ai.recommendations.hybrid import HybridRecommendation, recommend_hybrid
from pricepilot_ai.recommendations.reranker import rerank_with_mmr
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_optional_user
from app.api.v1.assistant import _load_candidates
from app.db.session import get_db_session
from app.models.user import User
from app.schemas.recommendations import (
    BudgetBundleOut,
    BudgetBundleRequest,
    FeedbackIn,
    PersonalizedFeedOut,
    PersonalizedRecOut,
    StrategyMetricsOut,
)

router = APIRouter(prefix="/recommendations", tags=["recommendations"])
_feedback_collector = FeedbackCollector()


def _to_out(
    rec: HybridRecommendation,
    *,
    mmr_score: float | None = None,
    factors: dict[str, float] | None = None,
) -> PersonalizedRecOut:
    return PersonalizedRecOut(
        product_id=rec.product_id,
        slug=rec.slug,
        title=rec.title,
        price=rec.price,
        mmr_score=mmr_score if mmr_score is not None else rec.hybrid_score,
        hybrid_score=rec.hybrid_score,
        content_score=rec.content_score,
        collaborative_score=rec.collaborative_score,
        deal_score=rec.deal_score,
        strategy=rec.strategy,
        reason=rec.reason,
        factor_contributions=factors or {},
    )


@router.get("/personalized", response_model=PersonalizedFeedOut)
async def get_personalized_feed(
    session: Annotated[AsyncSession, Depends(get_db_session)],
    current_user: Annotated[User | None, Depends(get_optional_user)],
    max_budget: Annotated[Decimal | None, Query(gt=0)] = None,
    limit: Annotated[int, Query(ge=1, le=20)] = 5,
) -> PersonalizedFeedOut:
    """Return MMR-diversified hybrid recommendations tailored to the user's feedback profile."""
    user_id = str(current_user.id) if current_user else "anonymous"
    candidates = await _load_candidates(session)
    profile = _feedback_collector.update_user_profile(user_id)
    events = _feedback_collector.get_user_events(user_id)
    collab = ItemCollaborativeModel().fit(events) if events else None

    hybrid = recommend_hybrid(
        candidates,
        user_id=user_id,
        profile=profile,
        collab_model=collab,
        max_budget=max_budget,
        limit=max(limit * 2, 10),
    )
    reranked = rerank_with_mmr(hybrid, candidates, limit=limit)
    strategy = reranked[0].recommendation.strategy if reranked else "hybrid_content_deal"
    _feedback_collector.record_impression(strategy, count=len(reranked))

    return PersonalizedFeedOut(
        user_id=user_id,
        strategy=strategy,
        recommendations=[
            _to_out(
                item.recommendation,
                mmr_score=item.mmr_score,
                factors=item.factor_contributions,
            )
            for item in reranked
        ],
    )


@router.post("/bundle", response_model=BudgetBundleOut)
async def optimize_shopping_bundle(
    payload: BudgetBundleRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    current_user: Annotated[User | None, Depends(get_optional_user)],
) -> BudgetBundleOut:
    """Select an optimal multi-item product bundle within a total budget cap."""
    user_id = str(current_user.id) if current_user else "anonymous"
    candidates = await _load_candidates(session)
    profile = _feedback_collector.update_user_profile(user_id)
    hybrid = recommend_hybrid(
        candidates,
        user_id=user_id,
        profile=profile,
        max_budget=payload.total_budget,
        limit=len(candidates),
    )
    category_map = {c.product_id: c.category for c in candidates}
    bundle = optimize_budget_bundle(
        hybrid,
        payload.total_budget,
        max_items=payload.max_items,
        one_per_category=payload.one_per_category,
        category_by_id=category_map,
    )
    return BudgetBundleOut(
        selected_items=[_to_out(item) for item in bundle.selected_items],
        total_cost=bundle.total_cost,
        remaining_budget=bundle.remaining_budget,
        total_utility=bundle.total_utility,
        budget_utilization_pct=bundle.budget_utilization_pct,
        summary=bundle.summary,
    )


@router.post("/feedback", response_model=StrategyMetricsOut)
async def submit_recommendation_feedback(
    payload: FeedbackIn,
    current_user: Annotated[User | None, Depends(get_optional_user)],
) -> StrategyMetricsOut:
    """Record recommendation feedback and return updated strategy engagement metrics."""
    user_id = str(current_user.id) if current_user else "anonymous"
    _feedback_collector.record_signal(
        FeedbackSignal(
            user_id=user_id,
            product_id=payload.product_id,
            category=payload.category,
            brand=payload.brand,
            price=payload.price,
            action=payload.action,
            strategy=payload.strategy,
        )
    )
    metrics = _feedback_collector.strategy_report()[payload.strategy]
    return StrategyMetricsOut(
        strategy=metrics.strategy,
        impressions=metrics.impressions,
        clicks=metrics.clicks,
        conversions=metrics.conversions,
        dismissals=metrics.dismissals,
        ctr=metrics.ctr,
        conversion_rate=metrics.conversion_rate,
    )


@router.get("/metrics", response_model=list[StrategyMetricsOut])
async def list_recommendation_metrics() -> list[StrategyMetricsOut]:
    """Return CTR and conversion metrics across all active recommendation strategies."""
    report = _feedback_collector.strategy_report()
    return [
        StrategyMetricsOut(
            strategy=m.strategy,
            impressions=m.impressions,
            clicks=m.clicks,
            conversions=m.conversions,
            dismissals=m.dismissals,
            ctr=m.ctr,
            conversion_rate=m.conversion_rate,
        )
        for m in report.values()
    ]

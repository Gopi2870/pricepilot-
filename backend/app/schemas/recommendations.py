"""Pydantic schemas for Phase 18 production recommendation engine APIs."""

from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel, Field


class PersonalizedRecOut(BaseModel):
    """Personalized, MMR-reranked recommendation with factor attribution."""

    product_id: str
    slug: str
    title: str
    price: Decimal
    mmr_score: float
    hybrid_score: float
    content_score: float
    collaborative_score: float
    deal_score: float
    strategy: str
    reason: str
    factor_contributions: dict[str, float] = Field(default_factory=dict)


class PersonalizedFeedOut(BaseModel):
    """Personalized recommendation feed response."""

    user_id: str
    strategy: str
    recommendations: list[PersonalizedRecOut]


class BudgetBundleRequest(BaseModel):
    """Request to optimize a multi-item bundle within a total budget."""

    total_budget: Decimal = Field(gt=0)
    max_items: int = Field(default=3, ge=1, le=10)
    one_per_category: bool = True


class BudgetBundleOut(BaseModel):
    """Optimized multi-item shopping bundle within budget."""

    selected_items: list[PersonalizedRecOut]
    total_cost: Decimal
    remaining_budget: Decimal
    total_utility: float
    budget_utilization_pct: float
    summary: str


class FeedbackIn(BaseModel):
    """Explicit or implicit user interaction feedback signal."""

    product_id: str
    category: str
    brand: str
    price: Decimal = Field(gt=0)
    action: str = Field(pattern="^(click|wishlist|alert|purchase|dismiss)$")
    strategy: str = "hybrid_personalized"


class StrategyMetricsOut(BaseModel):
    """Engagement and CTR report for a recommendation strategy."""

    strategy: str
    impressions: int
    clicks: int
    conversions: int
    dismissals: int
    ctr: float
    conversion_rate: float

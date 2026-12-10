"""FastAPI endpoints for coupon validation, landed-cost, seller trust, and deal ranking."""

from __future__ import annotations

from fastapi import APIRouter

from app.schemas.deal_intelligence import (
    CouponEvaluateRequest,
    CouponEvaluateResponse,
    CouponEvaluationOut,
    DealCandidateIn,
    LandedCostRequest,
    LandedCostResponse,
    RankedDealOut,
    SellerScoreRequest,
    SellerScoreResponse,
)
from app.services.intelligence.coupon_engine import CouponDiscoveryEngine, CouponOffer
from app.services.intelligence.deal_ranker import DealCandidate, DealRankingEngine
from app.services.intelligence.landed_cost import (
    RegionalLandedCostEstimator,
    ShippingPolicy,
)
from app.services.intelligence.seller_scorer import SellerMetrics, SellerReputationScorer

router = APIRouter(prefix="/deal-intelligence", tags=["deal-intelligence"])

_COUPON_ENGINE = CouponDiscoveryEngine()
_LANDED_COST = RegionalLandedCostEstimator()
_SELLER_SCORER = SellerReputationScorer()
_DEAL_RANKER = DealRankingEngine()


@router.post("/coupons/evaluate", response_model=CouponEvaluateResponse)
async def evaluate_coupons(payload: CouponEvaluateRequest) -> CouponEvaluateResponse:
    """Validate authorized coupons and return the highest-savings combination."""
    offers = [
        CouponOffer(
            code=c.code,
            store_slug=c.store_slug,
            discount_type=c.discount_type,
            discount_value=c.discount_value,
            min_order_amount=c.min_order_amount,
            max_discount_amount=c.max_discount_amount,
            allowed_categories=tuple(c.allowed_categories),
            expires_at=c.expires_at,
            stackable=c.stackable,
            source=c.source,
        )
        for c in payload.coupons
    ]
    applied, total_savings, final_price = _COUPON_ENGINE.best_coupon_combo(
        offers,
        cart_subtotal=payload.cart_subtotal,
        category=payload.category,
        store_slug=payload.store_slug,
    )
    return CouponEvaluateResponse(
        total_savings=total_savings,
        final_price=final_price,
        applied_coupons=[
            CouponEvaluationOut(
                code=ev.code,
                eligible=ev.eligible,
                discount_amount=ev.discount_amount,
                final_price=ev.final_price,
                reason=ev.reason,
            )
            for ev in applied
        ],
    )


@router.post("/landed-cost", response_model=LandedCostResponse)
async def estimate_landed_cost(payload: LandedCostRequest) -> LandedCostResponse:
    """Estimate shipping, regional tax, and total checkout cost."""
    policy = ShippingPolicy(
        flat_rate=payload.flat_shipping_rate,
        free_shipping_threshold=payload.free_shipping_threshold,
    )
    est = _LANDED_COST.estimate(
        payload.item_price,
        region_code=payload.region_code,
        shipping_policy=policy,
        expedited=payload.expedited,
        tax_included=payload.tax_included,
    )
    return LandedCostResponse(
        item_price=est.item_price,
        shipping_cost=est.shipping_cost,
        tax_amount=est.tax_amount,
        total_landed_cost=est.total_landed_cost,
        free_shipping_applied=est.free_shipping_applied,
        tax_rate=est.tax_rate,
        region_code=est.region_code,
    )


@router.post("/seller-score", response_model=SellerScoreResponse)
async def score_seller(payload: SellerScoreRequest) -> SellerScoreResponse:
    """Compute trust score and tier for a marketplace seller."""
    report = _SELLER_SCORER.score(
        SellerMetrics(
            seller_name=payload.seller_name,
            rating=payload.rating,
            review_count=payload.review_count,
            on_time_fulfillment_rate=payload.on_time_fulfillment_rate,
            return_window_days=payload.return_window_days,
            is_authorized_reseller=payload.is_authorized_reseller,
            dispute_rate=payload.dispute_rate,
        )
    )
    return SellerScoreResponse(
        seller_name=report.seller_name,
        trust_score=report.trust_score,
        tier=report.tier,
        flags=report.flags,
        summary=report.summary,
    )


@router.post("/rank", response_model=list[RankedDealOut])
async def rank_deals(candidates: list[DealCandidateIn]) -> list[RankedDealOut]:
    """Rank active deals while demoting suspicious price-anchor inflation."""
    ranked = _DEAL_RANKER.rank(
        [
            DealCandidate(
                deal_id=c.deal_id,
                title=c.title,
                current_price=c.current_price,
                typical_price=c.typical_price,
                seller_trust_score=c.seller_trust_score,
                suspicious_spike=c.suspicious_spike,
                expires_at=c.expires_at,
                popularity_score=c.popularity_score,
            )
            for c in candidates
        ]
    )
    return [
        RankedDealOut(
            deal_id=r.deal_id,
            title=r.title,
            composite_score=r.composite_score,
            discount_pct=r.discount_pct,
            is_verified_deal=r.is_verified_deal,
            badge=r.badge,
            reason=r.reason,
        )
        for r in ranked
    ]

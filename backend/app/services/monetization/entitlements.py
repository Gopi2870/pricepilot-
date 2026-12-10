"""Subscription tier entitlements, feature gates, and usage quota enforcement."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class TierEntitlements:
    """Feature limits and capabilities granted to a subscription tier."""

    plan_tier: str
    max_price_alerts: int
    max_wishlist_items: int
    max_forecast_horizon_days: int
    daily_assistant_queries: int
    bundle_optimizer_enabled: bool
    export_csv_enabled: bool


_TIER_MAP: dict[str, TierEntitlements] = {
    "free": TierEntitlements(
        plan_tier="free",
        max_price_alerts=5,
        max_wishlist_items=20,
        max_forecast_horizon_days=14,
        daily_assistant_queries=15,
        bundle_optimizer_enabled=False,
        export_csv_enabled=False,
    ),
    "pro": TierEntitlements(
        plan_tier="pro",
        max_price_alerts=100,
        max_wishlist_items=500,
        max_forecast_horizon_days=60,
        daily_assistant_queries=500,
        bundle_optimizer_enabled=True,
        export_csv_enabled=True,
    ),
    "premium": TierEntitlements(
        plan_tier="premium",
        max_price_alerts=100,
        max_wishlist_items=500,
        max_forecast_horizon_days=60,
        daily_assistant_queries=500,
        bundle_optimizer_enabled=True,
        export_csv_enabled=True,
    ),
}


@dataclass(frozen=True, slots=True)
class QuotaCheckResult:
    """Outcome of checking a user's current usage against tier entitlements."""

    allowed: bool
    resource: str
    current_usage: int
    limit: int
    remaining: int
    upgrade_required: bool
    message: str


def get_entitlements(plan_tier: str, *, status: str = "active") -> TierEntitlements:
    """Return entitlements for plan_tier, downgrading canceled/expired plans to free."""
    if status not in {"active", "trialing"}:
        return _TIER_MAP["free"]
    return _TIER_MAP.get(plan_tier.lower(), _TIER_MAP["free"])


def check_usage_quota(
    plan_tier: str,
    resource: str,
    current_usage: int,
    *,
    status: str = "active",
) -> QuotaCheckResult:
    """Evaluate whether a user can consume one more unit of a metered resource."""
    entitlements = get_entitlements(plan_tier, status=status)
    limit_map = {
        "price_alerts": entitlements.max_price_alerts,
        "wishlist_items": entitlements.max_wishlist_items,
        "assistant_queries": entitlements.daily_assistant_queries,
    }
    if resource not in limit_map:
        raise ValueError(f"Unsupported quota resource: {resource}")

    limit = limit_map[resource]
    allowed = current_usage < limit
    remaining = max(0, limit - current_usage)
    upgrade_required = not allowed and entitlements.plan_tier == "free"
    message = (
        f"Within {entitlements.plan_tier} quota ({current_usage}/{limit} used)."
        if allowed
        else (
            f"You've reached the {entitlements.plan_tier} limit of {limit} "
            f"{resource.replace('_', ' ')}. Upgrade to Pro for higher limits."
        )
    )
    return QuotaCheckResult(
        allowed=allowed,
        resource=resource,
        current_usage=current_usage,
        limit=limit,
        remaining=remaining,
        upgrade_required=upgrade_required,
        message=message,
    )

"""Free and Premium membership plan catalog, annual savings, and proration math."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class BillingPlan:
    """Membership plan pricing and marketing highlights."""

    tier: str
    name: str
    monthly_price: Decimal
    annual_price: Decimal
    trial_days: int
    annual_savings_pct: float
    highlights: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class BillingQuote:
    """Calculated checkout quote including proration credits and trial eligibility."""

    plan_tier: str
    billing_cycle: str
    subtotal: Decimal
    proration_credit: Decimal
    amount_due: Decimal
    trial_days: int


PLAN_CATALOG: dict[str, BillingPlan] = {
    "free": BillingPlan(
        tier="free",
        name="PricePilot Free",
        monthly_price=Decimal("0.00"),
        annual_price=Decimal("0.00"),
        trial_days=0,
        annual_savings_pct=0.0,
        highlights=(
            "Up to 5 active price alerts",
            "14-day AI price forecast",
            "Multi-store price comparison",
        ),
    ),
    "pro": BillingPlan(
        tier="pro",
        name="PricePilot Pro",
        monthly_price=Decimal("9.99"),
        annual_price=Decimal("89.99"),
        trial_days=7,
        annual_savings_pct=24.9,
        highlights=(
            "Up to 100 active price alerts",
            "60-day AI price forecast & seasonal insights",
            "Multi-item budget bundle optimizer & CSV export",
        ),
    ),
}


def get_plan(tier: str) -> BillingPlan:
    """Retrieve a billing plan by tier name, defaulting unknown tiers to ValueError."""
    normalized = "pro" if tier.lower() == "premium" else tier.lower()
    if normalized not in PLAN_CATALOG:
        raise ValueError(f"Unknown plan tier: {tier}")
    return PLAN_CATALOG[normalized]


def calculate_billing_quote(
    tier: str,
    billing_cycle: str = "monthly",
    *,
    remaining_days_in_period: int = 0,
    total_days_in_period: int = 30,
    current_tier: str = "free",
    is_trial_eligible: bool = False,
) -> BillingQuote:
    """Compute checkout amount due with proration credit and trial rules."""
    plan = get_plan(tier)
    cycle = billing_cycle.lower()
    if cycle not in {"monthly", "annual"}:
        raise ValueError(f"Unsupported billing cycle: {billing_cycle}")

    subtotal = plan.annual_price if cycle == "annual" else plan.monthly_price
    if plan.tier == "free":
        return BillingQuote(
            plan_tier="free",
            billing_cycle=cycle,
            subtotal=Decimal("0.00"),
            proration_credit=Decimal("0.00"),
            amount_due=Decimal("0.00"),
            trial_days=0,
        )

    if is_trial_eligible and plan.trial_days > 0:
        return BillingQuote(
            plan_tier=plan.tier,
            billing_cycle=cycle,
            subtotal=subtotal,
            proration_credit=Decimal("0.00"),
            amount_due=Decimal("0.00"),
            trial_days=plan.trial_days,
        )

    proration = Decimal("0.00")
    if (
        current_tier.lower() in {"pro", "premium"}
        and cycle == "annual"
        and remaining_days_in_period > 0
        and total_days_in_period > 0
    ):
        ratio = Decimal(remaining_days_in_period) / Decimal(total_days_in_period)
        proration = (plan.monthly_price * ratio).quantize(Decimal("0.01"))

    amount_due = max(Decimal("0.00"), (subtotal - proration).quantize(Decimal("0.01")))
    return BillingQuote(
        plan_tier=plan.tier,
        billing_cycle=cycle,
        subtotal=subtotal,
        proration_credit=proration,
        amount_due=amount_due,
        trial_days=0,
    )

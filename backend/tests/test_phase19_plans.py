"""Tests for Phase 19 PR #62: plan catalog and billing math."""

from decimal import Decimal

from app.services.monetization.plans import calculate_billing_quote, get_plan


def test_calculate_billing_quote_handles_trial_and_annual_proration() -> None:
    pro = get_plan("pro")
    assert pro.annual_savings_pct > 20.0

    trial_quote = calculate_billing_quote("pro", "monthly", is_trial_eligible=True)
    assert trial_quote.amount_due == Decimal("0.00")
    assert trial_quote.trial_days == 7

    upgrade_quote = calculate_billing_quote(
        "pro",
        "annual",
        current_tier="pro",
        remaining_days_in_period=15,
        total_days_in_period=30,
        is_trial_eligible=False,
    )
    assert upgrade_quote.proration_credit == Decimal("5.00")
    assert upgrade_quote.amount_due == Decimal("84.99")

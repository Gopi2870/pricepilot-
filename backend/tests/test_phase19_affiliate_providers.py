"""Tests for Phase 19 PR #66: affiliate network provider adapters."""

from decimal import Decimal

from app.services.monetization.affiliate_providers import build_default_affiliate_registry


def test_affiliate_adapters_inject_partner_tags_and_estimate_commissions() -> None:
    registry = build_default_affiliate_registry()
    assert {"amazon", "bestbuy", "ebay", "simulated"} <= set(registry.keys())

    amazon = registry["amazon"]
    tagged = amazon.build_tagged_url(
        "https://www.amazon.com/dp/B09XS7JWHH?psc=1",
        tracking_code="pp_clk_99",
    )
    assert "tag=pricepilot-20" in tagged.destination_url
    assert "ascsubtag=pp_clk_99" in tagged.destination_url
    assert "psc=1" in tagged.destination_url
    assert amazon.estimate_commission(Decimal("250.00")) == Decimal("10.00")

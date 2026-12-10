"""Tests for Phase 19 PR #61: subscription entitlements and usage quotas."""

from app.services.monetization.entitlements import check_usage_quota, get_entitlements


def test_get_entitlements_downgrades_canceled_pro_to_free() -> None:
    pro = get_entitlements("pro", status="active")
    assert pro.max_price_alerts == 100
    assert pro.bundle_optimizer_enabled is True

    canceled = get_entitlements("pro", status="canceled")
    assert canceled.plan_tier == "free"
    assert canceled.max_price_alerts == 5
    assert canceled.bundle_optimizer_enabled is False


def test_check_usage_quota_enforces_free_and_pro_limits() -> None:
    free_ok = check_usage_quota("free", "price_alerts", 4)
    assert free_ok.allowed is True
    assert free_ok.remaining == 1

    free_blocked = check_usage_quota("free", "price_alerts", 5)
    assert free_blocked.allowed is False
    assert free_blocked.upgrade_required is True

    pro_ok = check_usage_quota("pro", "price_alerts", 25)
    assert pro_ok.allowed is True
    assert pro_ok.remaining == 75

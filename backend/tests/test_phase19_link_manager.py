"""Tests for Phase 19 PR #67: affiliate link manager and URL sanitizer."""

import pytest

from app.services.monetization.link_manager import (
    UnsafeRedirectError,
    create_managed_affiliate_link,
    verify_managed_link_signature,
)


def test_create_managed_affiliate_link_signs_and_verifies() -> None:
    link = create_managed_affiliate_link(
        "https://www.bestbuy.com/site/sony-xm5/12345.p",
        network_key="bestbuy",
        tracking_code="pp_test_1",
        allowed_domains={"bestbuy.com"},
    )
    assert link.network_key == "bestbuy"
    assert link.domain == "www.bestbuy.com"
    assert "subId1=pp_test_1" in link.outbound_url
    assert (
        verify_managed_link_signature(link.tracking_code, link.outbound_url, link.signature)
        is True
    )
    assert (
        verify_managed_link_signature(link.tracking_code, "https://evil.test", link.signature)
        is False
    )


def test_validate_merchant_url_blocks_unsafe_schemes_and_private_ips() -> None:
    with pytest.raises(UnsafeRedirectError):
        create_managed_affiliate_link("javascript:alert(1)")

    with pytest.raises(UnsafeRedirectError):
        create_managed_affiliate_link("http://127.0.0.1/admin")

    with pytest.raises(UnsafeRedirectError):
        create_managed_affiliate_link(
            "https://untrusted.example.com/item",
            allowed_domains={"amazon.com", "bestbuy.com"},
        )

"""Affiliate network provider adapters, tag injection, and commission rate schedules."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse


@dataclass(frozen=True, slots=True)
class AffiliateNetworkConfig:
    """Configuration for an authorized affiliate network integration."""

    network_key: str
    display_name: str
    partner_tag: str
    tracking_param: str
    sub_id_param: str
    default_commission_rate: Decimal
    cookie_window_days: int = 30


@dataclass(frozen=True, slots=True)
class AffiliateTaggedLink:
    """Tagged outbound merchant URL with tracking attribution metadata."""

    network_key: str
    destination_url: str
    tracking_code: str
    estimated_commission_rate: Decimal


class AffiliateNetworkAdapter:
    """Adapter that decorates merchant URLs and estimates partner commissions."""

    def __init__(self, config: AffiliateNetworkConfig) -> None:
        self.config = config

    def build_tagged_url(
        self,
        raw_url: str,
        *,
        tracking_code: str,
    ) -> AffiliateTaggedLink:
        """Inject network partner tag and sub-ID tracking code into raw_url."""
        parsed = urlparse(raw_url)
        query_items = dict(parse_qsl(parsed.query, keep_blank_values=True))
        query_items[self.config.tracking_param] = self.config.partner_tag
        query_items[self.config.sub_id_param] = tracking_code
        updated = parsed._replace(query=urlencode(query_items))
        return AffiliateTaggedLink(
            network_key=self.config.network_key,
            destination_url=urlunparse(updated),
            tracking_code=tracking_code,
            estimated_commission_rate=self.config.default_commission_rate,
        )

    def estimate_commission(self, order_value: Decimal) -> Decimal:
        """Compute expected commission amount for an order value."""
        if order_value <= 0:
            return Decimal("0.00")
        return (order_value * self.config.default_commission_rate).quantize(
            Decimal("0.01")
        )


def build_default_affiliate_registry() -> dict[str, AffiliateNetworkAdapter]:
    """Build default adapters for Amazon, BestBuy/Impact, eBay/CJ, and simulated stores."""
    configs = [
        AffiliateNetworkConfig(
            network_key="amazon",
            display_name="Amazon Associates",
            partner_tag="pricepilot-20",
            tracking_param="tag",
            sub_id_param="ascsubtag",
            default_commission_rate=Decimal("0.04"),
            cookie_window_days=1,
        ),
        AffiliateNetworkConfig(
            network_key="bestbuy",
            display_name="Best Buy Partner Network",
            partner_tag="pp_impact_bb",
            tracking_param="irclickid",
            sub_id_param="subId1",
            default_commission_rate=Decimal("0.035"),
            cookie_window_days=7,
        ),
        AffiliateNetworkConfig(
            network_key="ebay",
            display_name="eBay Partner Network",
            partner_tag="pp_epn_01",
            tracking_param="campid",
            sub_id_param="customid",
            default_commission_rate=Decimal("0.03"),
            cookie_window_days=1,
        ),
        AffiliateNetworkConfig(
            network_key="simulated",
            display_name="PricePilot Sandbox Affiliate",
            partner_tag="pp_demo",
            tracking_param="pp_ref",
            sub_id_param="pp_sub",
            default_commission_rate=Decimal("0.05"),
            cookie_window_days=30,
        ),
    ]
    return {cfg.network_key: AffiliateNetworkAdapter(cfg) for cfg in configs}

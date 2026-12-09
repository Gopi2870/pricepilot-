"""Base provider contracts, rate limiting, retry handling, and freshness tracking."""

from __future__ import annotations

import asyncio
import time
from abc import ABC, abstractmethod
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import TypeVar

T = TypeVar("T")


@dataclass(frozen=True, slots=True)
class ProviderAuthConfig:
    """Authentication and rate-limit configuration for an external retail provider."""

    provider_key: str
    display_name: str
    api_key: str | None = None
    api_secret: str | None = None
    partner_tag: str | None = None
    requests_per_second: float = 5.0
    max_retries: int = 3
    freshness_ttl_minutes: int = 60

    @property
    def is_configured(self) -> bool:
        """Return True when real API credentials are present."""
        return bool(self.api_key)


@dataclass(slots=True)
class NormalizedOffer:
    """Normalized retail offer produced by a provider adapter."""

    external_product_id: str
    store_name: str
    store_slug: str
    store_domain: str
    provider_key: str
    seller_name: str
    seller_external_id: str
    seller_is_official: bool
    product_title: str
    product_slug: str
    brand_name: str
    category_name: str
    variant_sku: str
    variant_title: str
    currency: str
    price: Decimal
    original_price: Decimal | None
    shipping_cost: Decimal
    in_stock: bool
    stock_label: str
    product_url: str
    image_url: str | None
    specs: dict[str, object]
    attributes: dict[str, object]
    observed_at: datetime
    source_attribution: str
    is_simulated: bool = False
    gtin: str | None = None
    msrp: Decimal | None = None
    historical_prices: list[tuple[datetime, Decimal]] = field(default_factory=list)


@dataclass(slots=True)
class FreshnessStatus:
    """Tracks when a provider feed was last synced and whether it is stale."""

    provider_key: str
    last_synced_at: datetime | None
    ttl_minutes: int
    records_ingested: int = 0
    last_error: str | None = None

    @property
    def is_stale(self) -> bool:
        if self.last_synced_at is None:
            return True
        return datetime.now(UTC) - self.last_synced_at > timedelta(minutes=self.ttl_minutes)


class RateLimiter:
    """Simple async token-spacing rate limiter."""

    def __init__(self, requests_per_second: float) -> None:
        self._min_interval = 1.0 / max(requests_per_second, 0.1)
        self._last_call = 0.0
        self._lock = asyncio.Lock()

    async def acquire(self) -> None:
        async with self._lock:
            now = time.monotonic()
            wait_seconds = self._min_interval - (now - self._last_call)
            if wait_seconds > 0:
                await asyncio.sleep(wait_seconds)
            self._last_call = time.monotonic()


class ProviderError(Exception):
    """Raised when an external provider fails after exhausting retries."""


async def with_retries(
    operation: Callable[[], Awaitable[T]],
    *,
    max_retries: int = 3,
    base_delay_seconds: float = 0.1,
) -> T:
    """Execute an async provider operation with exponential backoff."""
    last_exc: Exception | None = None
    for attempt in range(max_retries + 1):
        try:
            return await operation()
        except Exception as exc:  # noqa: BLE001
            last_exc = exc
            if attempt >= max_retries:
                break
            await asyncio.sleep(base_delay_seconds * (2**attempt))
    raise ProviderError(f"Provider operation failed after {max_retries + 1} attempts") from last_exc


class RetailProvider(ABC):
    """Abstract base class for authorized retail and affiliate feed providers."""

    def __init__(self, config: ProviderAuthConfig) -> None:
        self.config = config
        self.rate_limiter = RateLimiter(config.requests_per_second)
        self.freshness = FreshnessStatus(
            provider_key=config.provider_key,
            last_synced_at=None,
            ttl_minutes=config.freshness_ttl_minutes,
        )

    @abstractmethod
    async def fetch_offers(self, query: str | None = None) -> list[NormalizedOffer]:
        """Fetch normalized product offers from the provider."""

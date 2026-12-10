"""Per-provider token-bucket rate limiter and circuit breaker."""

from __future__ import annotations

import time
from dataclasses import dataclass


@dataclass(slots=True)
class TokenBucketRateLimiter:
    """Token-bucket rate limiter with deterministic clock injection for testing."""

    capacity: float
    refill_rate_per_sec: float
    tokens: float | None = None
    last_refill_at: float | None = None

    def __post_init__(self) -> None:
        if self.tokens is None:
            self.tokens = float(self.capacity)
        if self.last_refill_at is None:
            self.last_refill_at = time.monotonic()

    def acquire(self, requested: float = 1.0, *, now: float | None = None) -> tuple[bool, float]:
        """Attempt to consume tokens; returns (allowed, retry_after_seconds)."""
        current = time.monotonic() if now is None else now
        assert self.tokens is not None and self.last_refill_at is not None
        elapsed = max(0.0, current - self.last_refill_at)
        self.tokens = min(
            float(self.capacity),
            self.tokens + elapsed * self.refill_rate_per_sec,
        )
        self.last_refill_at = current

        if self.tokens >= requested:
            self.tokens -= requested
            return True, 0.0

        deficit = requested - self.tokens
        wait_secs = deficit / self.refill_rate_per_sec if self.refill_rate_per_sec > 0 else 60.0
        return False, round(wait_secs, 3)


@dataclass(slots=True)
class CircuitBreaker:
    """Circuit breaker protecting upstream provider APIs from cascading failures."""

    failure_threshold: int = 3
    recovery_timeout_seconds: float = 60.0
    state: str = "closed"
    failure_count: int = 0
    opened_at: float | None = None

    def allow_request(self, *, now: float | None = None) -> bool:
        """Return True if a request is permitted under the current breaker state."""
        if self.state == "closed":
            return True
        if self.state == "open":
            current = time.monotonic() if now is None else now
            if (
                self.opened_at is not None
                and (current - self.opened_at) >= self.recovery_timeout_seconds
            ):
                self.state = "half_open"
                return True
            return False
        return True  # half_open permits probe

    def record_success(self) -> None:
        """Reset failure count and close the circuit."""
        self.failure_count = 0
        self.state = "closed"
        self.opened_at = None

    def record_failure(self, *, now: float | None = None) -> str:
        """Increment failure count and open circuit when threshold is reached."""
        self.failure_count += 1
        if self.failure_count >= self.failure_threshold:
            self.state = "open"
            self.opened_at = time.monotonic() if now is None else now
        return self.state


class ProviderTrafficGuard:
    """Coordinates rate limiting and circuit breaking across product data providers."""

    def __init__(self) -> None:
        self._limiters: dict[str, TokenBucketRateLimiter] = {}
        self._breakers: dict[str, CircuitBreaker] = {}

    def configure(
        self,
        provider_key: str,
        *,
        capacity: float = 10.0,
        refill_rate_per_sec: float = 2.0,
        failure_threshold: int = 3,
        recovery_timeout_seconds: float = 60.0,
    ) -> None:
        """Configure rate limiter and circuit breaker thresholds for a provider."""
        self._limiters[provider_key] = TokenBucketRateLimiter(
            capacity=capacity,
            refill_rate_per_sec=refill_rate_per_sec,
        )
        self._breakers[provider_key] = CircuitBreaker(
            failure_threshold=failure_threshold,
            recovery_timeout_seconds=recovery_timeout_seconds,
        )

    def can_call(self, provider_key: str, *, now: float | None = None) -> tuple[bool, str]:
        """Check both circuit breaker and token bucket before calling a provider."""
        breaker = self._breakers.get(provider_key)
        if breaker and not breaker.allow_request(now=now):
            return False, f"Circuit breaker open for {provider_key}."

        limiter = self._limiters.get(provider_key)
        if limiter:
            allowed, wait_secs = limiter.acquire(1.0, now=now)
            if not allowed:
                return False, f"Rate limit exceeded for {provider_key}; retry in {wait_secs}s."
        return True, "ok"

"""Tests for Phase 20 PR #72: token-bucket rate limiter and circuit breaker."""

from pricepilot_data.ingestion.rate_limiter import (
    CircuitBreaker,
    ProviderTrafficGuard,
    TokenBucketRateLimiter,
)


def test_token_bucket_refills_and_blocks_bursts() -> None:
    limiter = TokenBucketRateLimiter(capacity=2.0, refill_rate_per_sec=1.0, last_refill_at=0.0)
    assert limiter.acquire(1.0, now=0.0) == (True, 0.0)
    assert limiter.acquire(1.0, now=0.0) == (True, 0.0)

    allowed, wait = limiter.acquire(1.0, now=0.0)
    assert allowed is False
    assert wait == 1.0

    # After 1.2s, 1 token has refilled
    assert limiter.acquire(1.0, now=1.2)[0] is True


def test_circuit_breaker_opens_and_recovers_via_half_open() -> None:
    cb = CircuitBreaker(failure_threshold=2, recovery_timeout_seconds=30.0)
    assert cb.allow_request(now=0.0) is True
    cb.record_failure(now=1.0)
    assert cb.state == "closed"
    cb.record_failure(now=2.0)
    assert cb.state == "open"
    assert cb.allow_request(now=10.0) is False

    # Transitions to half_open after recovery timeout
    assert cb.allow_request(now=35.0) is True
    assert cb.state == "half_open"
    cb.record_success()
    assert cb.state == "closed"

    guard = ProviderTrafficGuard()
    guard.configure("bestbuy", capacity=1.0, refill_rate_per_sec=0.5)
    assert guard.can_call("bestbuy", now=100.0)[0] is True
    assert guard.can_call("bestbuy", now=100.0)[0] is False

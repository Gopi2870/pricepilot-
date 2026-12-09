"""Tests for security headers, request ID tracing, rate limiting, and /metrics."""

from __future__ import annotations

from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.middleware.security import InMemoryRateLimiterMiddleware


async def test_security_headers_and_metrics_endpoint() -> None:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        res = await client.get("/health")
        assert res.status_code == 200
        assert res.headers["X-Content-Type-Options"] == "nosniff"
        assert res.headers["X-Frame-Options"] == "DENY"
        assert "X-Request-ID" in res.headers
        assert "X-Process-Time-Ms" in res.headers

        metrics_res = await client.get("/metrics")
        assert metrics_res.status_code == 200
        assert "pricepilot_http_requests_total" in metrics_res.text


async def test_rate_limiter_blocks_excess_requests() -> None:
    limited_app = FastAPI()
    limited_app.add_middleware(InMemoryRateLimiterMiddleware, max_requests=2, window_seconds=60)

    @limited_app.get("/ping")
    async def ping() -> dict[str, str]:
        return {"ok": "true"}

    async with AsyncClient(
        transport=ASGITransport(app=limited_app), base_url="http://test"
    ) as client:
        assert (await client.get("/ping")).status_code == 200
        assert (await client.get("/ping")).status_code == 200
        blocked = await client.get("/ping")
        assert blocked.status_code == 429
        assert "Retry-After" in blocked.headers

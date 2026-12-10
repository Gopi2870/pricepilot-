"""HTTP integration tests for Phase 22 deal intelligence v2 endpoints."""

from __future__ import annotations

from collections.abc import AsyncIterator

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.fixture
async def client() -> AsyncIterator[AsyncClient]:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as http_client:
        yield http_client


async def test_deal_intelligence_endpoints(client: AsyncClient) -> None:
    coupon_res = await client.post(
        "/api/v1/deal-intelligence/coupons/evaluate",
        json={
            "cart_subtotal": "200.00",
            "store_slug": "audio-direct",
            "category": "audio",
            "coupons": [
                {
                    "code": "SAVE15",
                    "store_slug": "audio-direct",
                    "discount_type": "percent",
                    "discount_value": "15",
                    "stackable": True,
                },
                {
                    "code": "EXTRA10",
                    "store_slug": "audio-direct",
                    "discount_type": "fixed",
                    "discount_value": "10.00",
                    "stackable": True,
                },
            ],
        },
    )
    assert coupon_res.status_code == 200
    assert coupon_res.json()["total_savings"] == "40.00"

    landed_res = await client.post(
        "/api/v1/deal-intelligence/landed-cost",
        json={"item_price": "100.00", "region_code": "US-TX"},
    )
    assert landed_res.status_code == 200
    assert landed_res.json()["total_landed_cost"] == "106.25"

    seller_res = await client.post(
        "/api/v1/deal-intelligence/seller-score",
        json={
            "seller_name": "AudioDirect Official",
            "rating": 4.9,
            "review_count": 950,
            "is_authorized_reseller": True,
        },
    )
    assert seller_res.status_code == 200
    assert seller_res.json()["tier"] == "verified_partner"

    rank_res = await client.post(
        "/api/v1/deal-intelligence/rank",
        json=[
            {
                "deal_id": "d1",
                "title": "Headphones",
                "current_price": "140.00",
                "typical_price": "200.00",
                "seller_trust_score": 0.95,
            }
        ],
    )
    assert rank_res.status_code == 200
    assert rank_res.json()[0]["is_verified_deal"] is True

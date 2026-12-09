"""Provider health monitoring endpoints."""

from __future__ import annotations

import os
from typing import Annotated

from fastapi import APIRouter, Depends
from pricepilot_data.providers.bestbuy import BestBuyProvider
from pricepilot_data.providers.ebay import EbayBrowseProvider
from pricepilot_data.providers.registry import ProviderRegistry
from pricepilot_data.providers.simulated import SimulatedCatalogProvider

from app.api.deps import require_roles
from app.models.user import User

router = APIRouter(prefix="/providers", tags=["providers"])


def build_default_registry() -> ProviderRegistry:
    """Build a registry reflecting current environment provider credentials."""
    registry = ProviderRegistry()
    registry.register(SimulatedCatalogProvider())
    registry.register(BestBuyProvider(api_key=os.getenv("BESTBUY_API_KEY") or None))
    registry.register(EbayBrowseProvider(bearer_token=os.getenv("EBAY_APP_ID") or None))
    return registry


@router.get("/health")
async def list_provider_health(
    _admin: Annotated[User, Depends(require_roles("admin"))],
) -> list[dict[str, object]]:
    """Return configuration and freshness status for all registered retail providers."""
    registry = build_default_registry()
    return [
        {
            "provider_key": snap.provider_key,
            "display_name": snap.display_name,
            "is_configured": snap.is_configured,
            "is_stale": snap.is_stale,
            "records_ingested": snap.records_ingested,
            "last_synced_at": snap.last_synced_at,
            "last_error": snap.last_error,
        }
        for snap in registry.health_report()
    ]

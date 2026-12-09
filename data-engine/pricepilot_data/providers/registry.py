"""Registry and health-monitoring snapshot for configured retail providers."""

from __future__ import annotations

from dataclasses import dataclass

from pricepilot_data.providers.base import RetailProvider


@dataclass(frozen=True, slots=True)
class ProviderHealthSnapshot:
    """Health and freshness summary for a single retail data provider."""

    provider_key: str
    display_name: str
    is_configured: bool
    is_stale: bool
    records_ingested: int
    last_synced_at: str | None
    last_error: str | None


class ProviderRegistry:
    """Tracks registered retail providers and reports their operational health."""

    def __init__(self) -> None:
        self._providers: dict[str, RetailProvider] = {}

    def register(self, provider: RetailProvider) -> None:
        self._providers[provider.config.provider_key] = provider

    def get(self, provider_key: str) -> RetailProvider | None:
        return self._providers.get(provider_key)

    def health_report(self) -> list[ProviderHealthSnapshot]:
        snapshots: list[ProviderHealthSnapshot] = []
        for provider in self._providers.values():
            f = provider.freshness
            snapshots.append(
                ProviderHealthSnapshot(
                    provider_key=provider.config.provider_key,
                    display_name=provider.config.display_name,
                    is_configured=provider.config.is_configured,
                    is_stale=f.is_stale,
                    records_ingested=f.records_ingested,
                    last_synced_at=f.last_synced_at.isoformat() if f.last_synced_at else None,
                    last_error=f.last_error,
                )
            )
        return snapshots

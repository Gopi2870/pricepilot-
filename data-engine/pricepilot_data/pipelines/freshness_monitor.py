"""Pipeline freshness SLA monitoring and provider health evaluation."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime


@dataclass(frozen=True)
class FreshnessSLA:
    """Service-level agreement thresholds for a data provider."""

    provider: str
    max_staleness_minutes: float = 120.0
    min_pass_rate: float = 0.90
    max_dlq_backlog: int = 25


@dataclass(frozen=True)
class ProviderRunSnapshot:
    """Latest observed pipeline run telemetry for a provider."""

    provider: str
    completed_at: datetime
    pass_rate: float
    dlq_backlog: int = 0


@dataclass(frozen=True)
class ProviderFreshnessReport:
    """Health and freshness evaluation for a single provider."""

    provider: str
    status: str
    staleness_minutes: float | None
    latest_run_at: datetime | None
    pass_rate: float | None
    dlq_backlog: int
    breaches: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class PipelineHealthSummary:
    """Aggregate health across all monitored data providers."""

    total_providers: int
    healthy_count: int
    degraded_count: int
    stale_count: int
    reports: list[ProviderFreshnessReport] = field(default_factory=list)


class FreshnessMonitor:
    """Tracks pipeline run freshness, quality pass rates, and DLQ backlog."""

    def __init__(self) -> None:
        self._slas: dict[str, FreshnessSLA] = {}
        self._runs: dict[str, ProviderRunSnapshot] = {}

    def register_sla(self, sla: FreshnessSLA) -> None:
        """Register or update the freshness SLA for a provider."""
        self._slas[sla.provider] = sla

    def record_run(
        self,
        provider: str,
        *,
        completed_at: datetime,
        pass_rate: float,
        dlq_backlog: int = 0,
    ) -> None:
        """Record the latest completed ETL run telemetry for a provider."""
        ts = completed_at if completed_at.tzinfo else completed_at.replace(tzinfo=UTC)
        self._runs[provider] = ProviderRunSnapshot(
            provider=provider,
            completed_at=ts,
            pass_rate=pass_rate,
            dlq_backlog=dlq_backlog,
        )

    def evaluate_provider(
        self,
        provider: str,
        *,
        now: datetime | None = None,
    ) -> ProviderFreshnessReport:
        """Evaluate freshness and quality SLA compliance for a single provider."""
        ref_now = now or datetime.now(UTC)
        sla = self._slas.get(provider, FreshnessSLA(provider=provider))
        run = self._runs.get(provider)

        if run is None:
            return ProviderFreshnessReport(
                provider=provider,
                status="stale",
                staleness_minutes=None,
                latest_run_at=None,
                pass_rate=None,
                dlq_backlog=0,
                breaches=["no_runs_recorded"],
            )

        staleness = max(0.0, round((ref_now - run.completed_at).total_seconds() / 60.0, 2))
        breaches: list[str] = []
        is_stale = staleness > sla.max_staleness_minutes
        if is_stale:
            breaches.append(
                f"staleness_{staleness}m_exceeds_{sla.max_staleness_minutes}m"
            )
        if run.pass_rate < sla.min_pass_rate:
            breaches.append(
                f"pass_rate_{run.pass_rate}_below_{sla.min_pass_rate}"
            )
        if run.dlq_backlog > sla.max_dlq_backlog:
            breaches.append(
                f"dlq_backlog_{run.dlq_backlog}_exceeds_{sla.max_dlq_backlog}"
            )

        if is_stale:
            status = "stale"
        elif breaches:
            status = "degraded"
        else:
            status = "healthy"

        return ProviderFreshnessReport(
            provider=provider,
            status=status,
            staleness_minutes=staleness,
            latest_run_at=run.completed_at,
            pass_rate=run.pass_rate,
            dlq_backlog=run.dlq_backlog,
            breaches=breaches,
        )

    def evaluate_all(self, *, now: datetime | None = None) -> PipelineHealthSummary:
        """Evaluate all registered or observed providers."""
        providers = sorted(set(self._slas) | set(self._runs))
        reports = [self.evaluate_provider(p, now=now) for p in providers]
        healthy = sum(1 for r in reports if r.status == "healthy")
        degraded = sum(1 for r in reports if r.status == "degraded")
        stale = sum(1 for r in reports if r.status == "stale")
        return PipelineHealthSummary(
            total_providers=len(reports),
            healthy_count=healthy,
            degraded_count=degraded,
            stale_count=stale,
            reports=reports,
        )

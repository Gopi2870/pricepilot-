"""Tests for Phase 20 pipeline freshness SLA monitor."""

import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

DATA_ENGINE_ROOT = Path(__file__).resolve().parents[2] / "data-engine"
if str(DATA_ENGINE_ROOT) not in sys.path:
    sys.path.insert(0, str(DATA_ENGINE_ROOT))

from pricepilot_data.pipelines.freshness_monitor import (  # noqa: E402
    FreshnessMonitor,
    FreshnessSLA,
)


def test_freshness_monitor_classifies_healthy_degraded_and_stale_providers() -> None:
    now = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)
    monitor = FreshnessMonitor()
    monitor.register_sla(FreshnessSLA(provider="amazon", max_staleness_minutes=60.0))
    monitor.register_sla(FreshnessSLA(provider="bestbuy", min_pass_rate=0.95, max_dlq_backlog=10))
    monitor.register_sla(FreshnessSLA(provider="walmart", max_staleness_minutes=30.0))

    monitor.record_run("amazon", completed_at=now - timedelta(minutes=15), pass_rate=0.98)
    monitor.record_run(
        "bestbuy",
        completed_at=now - timedelta(minutes=20),
        pass_rate=0.82,
        dlq_backlog=18,
    )
    monitor.record_run("walmart", completed_at=now - timedelta(minutes=90), pass_rate=0.99)

    summary = monitor.evaluate_all(now=now)
    assert summary.total_providers == 3
    assert summary.healthy_count == 1
    assert summary.degraded_count == 1
    assert summary.stale_count == 1

    by_provider = {r.provider: r for r in summary.reports}
    assert by_provider["amazon"].status == "healthy"
    assert by_provider["bestbuy"].status == "degraded"
    assert len(by_provider["bestbuy"].breaches) == 2
    assert by_provider["walmart"].status == "stale"

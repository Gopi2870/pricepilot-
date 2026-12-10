"""Admin endpoints for executing ETL pipelines, monitoring freshness, and replaying DLQ."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pricepilot_data.ingestion.dlq import DeadLetterQueue
from pricepilot_data.pipelines.etl_pipeline import StagedETLPipeline
from pricepilot_data.pipelines.freshness_monitor import FreshnessMonitor
from pricepilot_data.storage.snapshot_store import PriceSnapshotStore

from app.api.deps import require_roles
from app.models.user import User
from app.schemas.pipelines import (
    DLQReplayResponse,
    PipelineHealthProviderOut,
    PipelineHealthResponse,
    PipelineIngestRequest,
    PipelineIngestResponse,
    TransformedOfferOut,
)

router = APIRouter(prefix="/pipelines", tags=["pipelines"])

_DLQ = DeadLetterQueue()
_SNAPSHOT_STORE = PriceSnapshotStore()
_FRESHNESS_MONITOR = FreshnessMonitor()


@router.post("/ingest", response_model=PipelineIngestResponse)
async def run_pipeline_ingest(
    payload: PipelineIngestRequest,
    _admin: Annotated[User, Depends(require_roles("admin"))],
) -> PipelineIngestResponse:
    """Run staged ETL ingestion for a raw feed and persist validated snapshots."""
    pipeline = StagedETLPipeline(target_currency=payload.target_currency, dlq=_DLQ)
    try:
        result = pipeline.run_feed(
            provider=payload.provider,
            raw_content=payload.raw_content,
            feed_format=payload.feed_format,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    snap_res = _SNAPSHOT_STORE.write_offers(payload.provider, result.offers)
    pass_rate = (
        round(result.validated_count / result.parsed_count, 4)
        if result.parsed_count > 0
        else 0.0
    )
    dlq_backlog = _DLQ.stats().get("pending", 0) + _DLQ.stats().get("retrying", 0)
    _FRESHNESS_MONITOR.record_run(
        payload.provider,
        completed_at=datetime.now(UTC),
        pass_rate=pass_rate,
        dlq_backlog=dlq_backlog,
    )

    return PipelineIngestResponse(
        provider=result.provider,
        total_input_rows=result.total_input_rows,
        parsed_count=result.parsed_count,
        normalized_count=result.normalized_count,
        validated_count=result.validated_count,
        dead_lettered_count=result.dead_lettered_count,
        blocked_by_traffic_guard=result.blocked_by_traffic_guard,
        snapshot_written=snap_res.written_count,
        offers=[
            TransformedOfferOut(
                external_id=o.external_id,
                title=o.title,
                provider=o.provider,
                normalized_price=o.normalized_price,
                target_currency=o.target_currency,
                landed_price=o.landed_price,
                quality_score=o.quality_score,
                in_stock=o.in_stock,
            )
            for o in result.offers
        ],
    )


@router.get("/health", response_model=PipelineHealthResponse)
async def get_pipeline_health(
    _admin: Annotated[User, Depends(require_roles("admin"))],
) -> PipelineHealthResponse:
    """Return freshness SLA health and DLQ counts across monitored providers."""
    summary = _FRESHNESS_MONITOR.evaluate_all()
    return PipelineHealthResponse(
        total_providers=summary.total_providers,
        healthy_count=summary.healthy_count,
        degraded_count=summary.degraded_count,
        stale_count=summary.stale_count,
        dlq_stats=_DLQ.stats(),
        providers=[
            PipelineHealthProviderOut(
                provider=r.provider,
                status=r.status,
                staleness_minutes=r.staleness_minutes,
                latest_run_at=r.latest_run_at,
                pass_rate=r.pass_rate,
                dlq_backlog=r.dlq_backlog,
                breaches=r.breaches,
            )
            for r in summary.reports
        ],
    )


@router.post("/dlq/replay", response_model=DLQReplayResponse)
async def replay_pipeline_dlq(
    _admin: Annotated[User, Depends(require_roles("admin"))],
) -> DLQReplayResponse:
    """Replay due dead-letter queue entries and return updated queue stats."""
    report = _DLQ.replay(lambda entry: bool(entry.payload.get("external_id")))
    return DLQReplayResponse(
        attempted=report.attempted,
        recovered=report.recovered,
        rescheduled=report.rescheduled,
        poisoned=report.poisoned,
        dlq_stats=_DLQ.stats(),
    )

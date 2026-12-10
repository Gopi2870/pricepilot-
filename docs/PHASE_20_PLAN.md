# Phase 20 – Data Engineering & Ingestion Pipelines (10-PR Plan)

## Objective
Expand `data-engine/pricepilot_data/` with production ingestion scheduling, rate limiting, streaming feed parsing, multi-currency normalization, data quality gates, dead-letter queuing, staged ETL pipelines, snapshot storage, freshness monitoring, and backend pipeline APIs.

## Planned Pull Requests (#71 – #80)

| Order | Branch | Title | Key Deliverables | Acceptance Criteria |
|---|---|---|---|---|
| 1 (#71) | `feature/phase20-ingestion-scheduler` | Ingestion job contracts & watermark scheduler | `data-engine/pricepilot_data/ingestion/scheduler.py`, tests, Phase 20 plan | Schedules incremental provider sync jobs with watermarks and exponential backoff. |
| 2 (#72) | `feature/phase20-rate-limiter` | Token-bucket rate limiter & circuit breaker | `data-engine/pricepilot_data/ingestion/rate_limiter.py`, tests | Enforces per-provider RPM/RPS quotas and circuit-breaker state transitions. |
| 3 (#73) | `feature/phase20-feed-parser` | Streaming CSV/JSON feed parser | `data-engine/pricepilot_data/ingestion/feed_parser.py`, tests | Parses feeds in chunks, quarantines malformed rows, and deduplicates by checksum. |
| 4 (#74) | `feature/phase20-currency-normalizer` | Multi-currency & landed-cost normalizer | `data-engine/pricepilot_data/normalization/currency.py`, tests | Converts currencies via FX table and computes landed cost with shipping/tax. |
| 5 (#75) | `feature/phase20-data-quality-gates` | Data quality & anomaly gates | `data-engine/pricepilot_data/validation/quality_gates.py`, tests | Flags stale offers, extreme price jumps, and incomplete records. |
| 6 (#76) | `feature/phase20-dead-letter-queue` | Dead-letter queue & selective replay | `data-engine/pricepilot_data/ingestion/dlq.py`, tests | Captures failed records with error context and supports bounded retries. |
| 7 (#77) | `feature/phase20-etl-pipeline` | Staged ETL pipeline orchestrator | `data-engine/pricepilot_data/pipelines/etl_pipeline.py`, tests | Executes Extract -> Normalize -> Validate -> Load with per-stage metrics. |
| 8 (#78) | `feature/phase20-snapshot-storage` | Partitioned time-series snapshot store | `data-engine/pricepilot_data/storage/snapshot_store.py`, tests | Writes partitioned JSONL snapshots, indexes manifests, and prunes retention. |
| 9 (#79) | `feature/phase20-freshness-monitor` | Provider freshness & SLA monitor | `data-engine/pricepilot_data/pipelines/freshness_monitor.py`, tests | Tracks sync lag, error budgets, and generates stale-catalog alerts. |
| 10 (#80) | `feature/phase20-pipeline-api-tests` | Data pipeline APIs & integration tests | `backend/app/api/v1/pipelines.py`, schemas, regression tests | Exposes ETL trigger, DLQ inspection, and freshness SLA endpoints. |

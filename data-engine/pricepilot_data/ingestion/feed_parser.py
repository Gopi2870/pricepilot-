"""Streaming CSV/JSON/NDJSON product feed parser with quarantine and checksum dedup."""

from __future__ import annotations

import csv
import hashlib
import io
import json
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation


@dataclass(frozen=True, slots=True)
class ParsedFeedRecord:
    """Normalized record parsed from an authorized product feed."""

    external_id: str
    title: str
    price: Decimal
    currency: str
    url: str
    checksum: str
    raw: dict[str, object] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class FeedParseError:
    """Quarantined malformed feed row with line/row number and reason."""

    row_number: int
    reason: str
    raw_payload: str


@dataclass(frozen=True, slots=True)
class FeedParseBatch:
    """Result of parsing a CSV, JSON, or NDJSON product feed."""

    records: list[ParsedFeedRecord] = field(default_factory=list)
    errors: list[FeedParseError] = field(default_factory=list)
    duplicates_skipped: int = 0


_DEFAULT_FIELD_MAP: dict[str, str] = {
    "external_id": "external_id",
    "title": "title",
    "price": "price",
    "currency": "currency",
    "url": "url",
}


def _compute_checksum(external_id: str, title: str, price: Decimal) -> str:
    payload = f"{external_id}|{title}|{price}".encode()
    return hashlib.sha256(payload).hexdigest()[:24]


def _normalize_row(
    row: dict[str, object],
    *,
    row_number: int,
    field_map: dict[str, str],
) -> ParsedFeedRecord | FeedParseError:
    ext_key = field_map.get("external_id", "external_id")
    title_key = field_map.get("title", "title")
    price_key = field_map.get("price", "price")
    curr_key = field_map.get("currency", "currency")
    url_key = field_map.get("url", "url")

    external_id = str(row.get(ext_key) or "").strip()
    title = str(row.get(title_key) or "").strip()
    url = str(row.get(url_key) or "").strip()
    currency = str(row.get(curr_key) or "USD").strip().upper() or "USD"

    if not external_id or not title or not url:
        return FeedParseError(
            row_number=row_number,
            reason="Missing required external_id, title, or url.",
            raw_payload=json.dumps(row, default=str),
        )

    try:
        price = Decimal(str(row.get(price_key, "")).replace("$", "").replace(",", "").strip())
    except InvalidOperation:
        return FeedParseError(
            row_number=row_number,
            reason="Invalid decimal price.",
            raw_payload=json.dumps(row, default=str),
        )

    if price <= 0:
        return FeedParseError(
            row_number=row_number,
            reason="Price must be positive.",
            raw_payload=json.dumps(row, default=str),
        )

    quantized = price.quantize(Decimal("0.01"))
    return ParsedFeedRecord(
        external_id=external_id,
        title=title,
        price=quantized,
        currency=currency,
        url=url,
        checksum=_compute_checksum(external_id, title, quantized),
        raw=dict(row),
    )


def parse_csv_feed(
    text: str,
    *,
    field_map: dict[str, str] | None = None,
    deduplicate: bool = True,
) -> FeedParseBatch:
    """Parse a CSV feed string, quarantining malformed rows and skipping duplicates."""
    fmap = field_map or _DEFAULT_FIELD_MAP
    reader = csv.DictReader(io.StringIO(text.strip()))
    records: list[ParsedFeedRecord] = []
    errors: list[FeedParseError] = []
    seen: set[str] = set()
    dups = 0

    for idx, row in enumerate(reader, start=1):
        parsed = _normalize_row(dict(row), row_number=idx, field_map=fmap)
        if isinstance(parsed, FeedParseError):
            errors.append(parsed)
            continue
        if deduplicate and parsed.checksum in seen:
            dups += 1
            continue
        seen.add(parsed.checksum)
        records.append(parsed)

    return FeedParseBatch(records=records, errors=errors, duplicates_skipped=dups)


def parse_json_feed(
    text: str,
    *,
    field_map: dict[str, str] | None = None,
    deduplicate: bool = True,
) -> FeedParseBatch:
    """Parse a JSON array or NDJSON feed string with quarantine and deduplication."""
    fmap = field_map or _DEFAULT_FIELD_MAP
    stripped = text.strip()
    if not stripped:
        return FeedParseBatch()

    raw_items: list[tuple[int, object]] = []
    if stripped.startswith("["):
        loaded = json.loads(stripped)
        if isinstance(loaded, list):
            raw_items = [(idx, item) for idx, item in enumerate(loaded, start=1)]
    else:
        for idx, line in enumerate(stripped.splitlines(), start=1):
            line_s = line.strip()
            if not line_s:
                continue
            try:
                raw_items.append((idx, json.loads(line_s)))
            except json.JSONDecodeError as exc:
                raw_items.append((idx, exc))

    records: list[ParsedFeedRecord] = []
    errors: list[FeedParseError] = []
    seen: set[str] = set()
    dups = 0

    for idx, item in raw_items:
        if isinstance(item, Exception) or not isinstance(item, dict):
            errors.append(
                FeedParseError(
                    row_number=idx,
                    reason="Malformed JSON object.",
                    raw_payload=str(item),
                )
            )
            continue
        parsed = _normalize_row(item, row_number=idx, field_map=fmap)
        if isinstance(parsed, FeedParseError):
            errors.append(parsed)
            continue
        if deduplicate and parsed.checksum in seen:
            dups += 1
            continue
        seen.add(parsed.checksum)
        records.append(parsed)

    return FeedParseBatch(records=records, errors=errors, duplicates_skipped=dups)

"""Tests for Phase 20 PR #73: streaming CSV/JSON feed parser."""

from decimal import Decimal

from pricepilot_data.ingestion.feed_parser import parse_csv_feed, parse_json_feed


def test_parse_csv_feed_quarantines_bad_rows_and_deduplicates() -> None:
    csv_text = (
        "sku,name,amount,curr,link\n"
        "SKU-1,Sony WH-1000XM5,$328.00,usd,https://example.com/1\n"
        "SKU-1,Sony WH-1000XM5,$328.00,usd,https://example.com/1\n"
        "SKU-2,Broken Item,not-a-price,usd,https://example.com/2\n"
    )
    batch = parse_csv_feed(
        csv_text,
        field_map={
            "external_id": "sku",
            "title": "name",
            "price": "amount",
            "currency": "curr",
            "url": "link",
        },
    )
    assert len(batch.records) == 1
    assert batch.records[0].price == Decimal("328.00")
    assert batch.duplicates_skipped == 1
    assert len(batch.errors) == 1
    assert batch.errors[0].row_number == 3


def test_parse_json_feed_supports_ndjson_with_error_isolation() -> None:
    ndjson = (
        '{"external_id":"A1","title":"Monitor 4K","price":"499.99","url":"https://ex.com/a1"}\n'
        '{bad json}\n'
        '{"external_id":"A2","title":"USB Hub","price":-5,"url":"https://ex.com/a2"}\n'
    )
    batch = parse_json_feed(ndjson)
    assert len(batch.records) == 1
    assert batch.records[0].external_id == "A1"
    assert len(batch.errors) == 2

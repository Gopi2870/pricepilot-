"""Side-by-side product specification diffing and winner highlighting."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

_HIGHER_IS_BETTER_KEYS = {
    "ram_gb",
    "storage_gb",
    "battery_hours",
    "refresh_rate_hz",
    "usb_c_pd_watts",
}


@dataclass(frozen=True, slots=True)
class ComparableProduct:
    """Product input for side-by-side comparison."""

    slug: str
    title: str
    brand: str
    price: Decimal
    specs: dict[str, object]


@dataclass(frozen=True, slots=True)
class SpecRow:
    """Single specification row across compared products."""

    spec_key: str
    values_by_slug: dict[str, object]
    differs: bool
    winner_slug: str | None


@dataclass(frozen=True, slots=True)
class ComparisonMatrix:
    """Structured side-by-side comparison matrix."""

    products: list[ComparableProduct]
    cheapest_slug: str | None
    spec_rows: list[SpecRow]
    summary: str


def build_comparison_matrix(products: list[ComparableProduct]) -> ComparisonMatrix:
    """Build a spec-diffing matrix with per-attribute winners and cheapest pick."""
    if not products:
        return ComparisonMatrix(
            products=[],
            cheapest_slug=None,
            spec_rows=[],
            summary="Select at least one product to compare.",
        )

    cheapest = min(products, key=lambda p: p.price)
    all_keys = sorted({k for p in products for k in p.specs})
    rows: list[SpecRow] = []

    for key in all_keys:
        values = {p.slug: p.specs.get(key) for p in products}
        distinct_strs = {str(v) for v in values.values() if v is not None}
        differs = len(distinct_strs) > 1

        winner_slug: str | None = None
        if differs and key in _HIGHER_IS_BETTER_KEYS:
            numeric_pairs: list[tuple[str, float]] = []
            for slug, val in values.items():
                if isinstance(val, (int, float)) and not isinstance(val, bool):
                    numeric_pairs.append((slug, float(val)))
            if numeric_pairs:
                max_val = max(v for _, v in numeric_pairs)
                winners = [s for s, v in numeric_pairs if v == max_val]
                if len(winners) == 1:
                    winner_slug = winners[0]

        rows.append(
            SpecRow(
                spec_key=key,
                values_by_slug=values,
                differs=differs,
                winner_slug=winner_slug,
            )
        )

    summary = f"{cheapest.title} offers the lowest price at ${cheapest.price}."
    return ComparisonMatrix(
        products=products,
        cheapest_slug=cheapest.slug,
        spec_rows=rows,
        summary=summary,
    )

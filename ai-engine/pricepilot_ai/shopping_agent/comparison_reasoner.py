"""Conversational product comparison reasoning built on the Phase 15 comparison matrix."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from decimal import Decimal

from pricepilot_ai.product_intelligence.comparison import (
    ComparableProduct,
    build_comparison_matrix,
)
from pricepilot_ai.recommendations.recommender import CandidateProduct


@dataclass(frozen=True, slots=True)
class ComparisonNarrative:
    """Humanized trade-off analysis across two or more catalog products."""

    cheapest_slug: str | None
    best_discount_slug: str | None
    price_spread: Decimal
    differing_specs: list[str] = field(default_factory=list)
    tradeoff_bullets: list[str] = field(default_factory=list)
    summary: str = ""


def compare_candidates_with_reasoning(
    candidates: Sequence[CandidateProduct],
) -> ComparisonNarrative:
    """Compare candidate products and explain price vs. spec trade-offs."""
    if not candidates:
        return ComparisonNarrative(
            cheapest_slug=None,
            best_discount_slug=None,
            price_spread=Decimal("0.00"),
            summary="No matching products were found to compare.",
        )

    if len(candidates) == 1:
        only = candidates[0]
        return ComparisonNarrative(
            cheapest_slug=only.slug,
            best_discount_slug=only.slug,
            price_spread=Decimal("0.00"),
            summary=(
                f"Only one matching product ({only.title} at ${only.price}) is available "
                "under your current filters."
            ),
        )

    comparable = [
        ComparableProduct(
            slug=c.slug,
            title=c.title,
            brand=c.brand,
            price=c.price,
            specs=dict(c.specs),
        )
        for c in candidates
    ]
    matrix = build_comparison_matrix(comparable)
    cheapest = min(candidates, key=lambda c: c.price)
    priciest = max(candidates, key=lambda c: c.price)
    best_discount = max(candidates, key=lambda c: c.discount_percent)
    spread = (priciest.price - cheapest.price).quantize(Decimal("0.01"))

    differing_specs = [row.spec_key for row in matrix.spec_rows if row.differs]
    bullets: list[str] = [
        f"Lowest price: {cheapest.title} at ${cheapest.price} "
        f"(saves ${spread} vs. {priciest.title})."
    ]
    if best_discount.discount_percent > 0:
        bullets.append(
            f"Deepest current discount: {best_discount.title} at "
            f"{best_discount.discount_percent:.0f}% off."
        )
    for row in matrix.spec_rows:
        if row.differs and row.winner_slug:
            winner_title = next(
                (c.title for c in candidates if c.slug == row.winner_slug),
                row.winner_slug,
            )
            bullets.append(
                f"{row.spec_key.replace('_', ' ').title()}: {winner_title} leads "
                f"({row.values_by_slug.get(row.winner_slug, 'n/a')})."
            )

    summary = (
        f"Comparing {len(candidates)} options: {cheapest.title} wins on price (${cheapest.price}), "
        f"with a ${spread} spread across the group."
    )
    if differing_specs:
        summary += f" Key spec differences: {', '.join(differing_specs[:4])}."

    return ComparisonNarrative(
        cheapest_slug=cheapest.slug,
        best_discount_slug=best_discount.slug,
        price_spread=spread,
        differing_specs=differing_specs,
        tradeoff_bullets=bullets,
        summary=summary,
    )

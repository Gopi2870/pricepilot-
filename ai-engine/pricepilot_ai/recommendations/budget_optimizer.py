"""Budget and multi-item basket optimization for recommendations."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from decimal import Decimal

from pricepilot_ai.recommendations.hybrid import HybridRecommendation


@dataclass(frozen=True, slots=True)
class OptimizedBundle:
    """Optimal subset of recommended products within a total budget cap."""

    selected_items: list[HybridRecommendation] = field(default_factory=list)
    total_cost: Decimal = Decimal("0.00")
    remaining_budget: Decimal = Decimal("0.00")
    total_utility: float = 0.0
    budget_utilization_pct: float = 0.0
    summary: str = ""


def optimize_budget_bundle(
    recommendations: Sequence[HybridRecommendation],
    total_budget: Decimal,
    *,
    max_items: int = 3,
    one_per_category: bool = False,
    category_by_id: dict[str, str] | None = None,
) -> OptimizedBundle:
    """Select the highest-utility subset of recommendations within total_budget."""
    if total_budget <= 0 or not recommendations or max_items <= 0:
        return OptimizedBundle(
            remaining_budget=max(Decimal("0.00"), total_budget),
            summary="No items could be selected within the specified budget.",
        )

    affordable = [r for r in recommendations if Decimal("0") < r.price <= total_budget]
    if not affordable:
        return OptimizedBundle(
            remaining_budget=total_budget.quantize(Decimal("0.01")),
            summary=f"No recommendations fit within your ${total_budget} total budget.",
        )

    if one_per_category and category_by_id:
        chosen: list[HybridRecommendation] = []
        used_cats: set[str] = set()
        spent = Decimal("0.00")
        ordered = sorted(
            affordable,
            key=lambda r: (
                -(r.hybrid_score / max(1.0, float(r.price))),
                -r.hybrid_score,
            ),
        )
        for rec in ordered:
            if len(chosen) >= max_items:
                break
            cat = category_by_id.get(rec.product_id, rec.product_id).lower()
            if cat in used_cats:
                continue
            if spent + rec.price <= total_budget:
                chosen.append(rec)
                used_cats.add(cat)
                spent += rec.price
    else:
        # Discretize budget into at most 1000 units for exact DP knapsack
        budget_float = float(total_budget)
        step = max(1.0, budget_float / 1000.0)
        cap = int(budget_float // step)

        # dp[k][c] = (best_utility, selected_indices)
        dp: list[list[tuple[float, list[int]]]] = [
            [(0.0, []) for _ in range(cap + 1)] for _ in range(max_items + 1)
        ]
        for idx, rec in enumerate(affordable):
            cost_units = max(1, int(round(float(rec.price) / step)))
            if cost_units > cap:
                continue
            val = rec.hybrid_score
            for k in range(max_items, 0, -1):
                for c in range(cap, cost_units - 1, -1):
                    prev_val, prev_idxs = dp[k - 1][c - cost_units]
                    cand_val = prev_val + val
                    if cand_val > dp[k][c][0]:
                        dp[k][c] = (cand_val, [*prev_idxs, idx])

        best_val = -1.0
        best_idxs: list[int] = []
        for k in range(1, max_items + 1):
            for c in range(cap + 1):
                val, idxs = dp[k][c]
                total_exact = sum((affordable[i].price for i in idxs), Decimal("0.00"))
                if total_exact <= total_budget and val > best_val:
                    best_val = val
                    best_idxs = idxs
        chosen = [affordable[i] for i in best_idxs]

    total_cost = sum((r.price for r in chosen), Decimal("0.00")).quantize(Decimal("0.01"))
    remaining = (total_budget - total_cost).quantize(Decimal("0.01"))
    utility = round(sum(r.hybrid_score for r in chosen), 4)
    util_pct = round(float(total_cost / total_budget) * 100.0, 2) if total_budget > 0 else 0.0

    summary = (
        f"Selected {len(chosen)} item(s) totaling ${total_cost} "
        f"(${remaining} remaining of your ${total_budget} budget)."
        if chosen
        else f"No combination fit within ${total_budget}."
    )
    return OptimizedBundle(
        selected_items=chosen,
        total_cost=total_cost,
        remaining_budget=remaining,
        total_utility=utility,
        budget_utilization_pct=util_pct,
        summary=summary,
    )

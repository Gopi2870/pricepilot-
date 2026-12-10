"""Explainable recommendation builder and grounded product source citations."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field

from pricepilot_ai.recommendations.recommender import CandidateProduct
from pricepilot_ai.shopping_agent.agent_core import ProductCitation
from pricepilot_ai.shopping_agent.budget_parser import BudgetConstraints
from pricepilot_ai.shopping_agent.nlu import NLUAnalysis


@dataclass(frozen=True, slots=True)
class ExplainedRecommendation:
    """Product citation paired with human-readable selection reasons."""

    citation: ProductCitation
    reasons: list[str] = field(default_factory=list)
    summary_line: str = ""


def build_explainable_citations(
    candidates: Sequence[CandidateProduct],
    *,
    nlu: NLUAnalysis,
    budget: BudgetConstraints,
    store_names: dict[str, str] | None = None,
    matched_attributes: dict[str, list[str]] | None = None,
) -> list[ExplainedRecommendation]:
    """Build grounded ProductCitations and natural-language selection reasons."""
    stores = store_names or {}
    attrs_map = matched_attributes or {}
    explained: list[ExplainedRecommendation] = []

    for candidate in candidates:
        reasons: list[str] = []
        if budget.max_price is not None:
            if candidate.price <= budget.max_price:
                reasons.append(f"within your ${budget.max_price} budget")
            else:
                reasons.append(f"just above your ${budget.max_price} target")

        if nlu.brands and any(b.lower() == candidate.brand.lower() for b in nlu.brands):
            reasons.append(f"matches your {candidate.brand} preference")

        matched_attrs = attrs_map.get(candidate.slug, [])
        if matched_attrs:
            reasons.append(f"includes {', '.join(matched_attrs[:2])}")

        if candidate.discount_percent >= 10.0:
            reasons.append(f"{candidate.discount_percent:.0f}% off")

        if not reasons:
            reasons.append("strong overall catalog match")

        reason_text = "; ".join(reasons)
        store_name = stores.get(candidate.slug)
        store_suffix = f" at {store_name}" if store_name else ""
        summary_line = f"{candidate.title} (${candidate.price}{store_suffix}) — {reason_text}."

        explained.append(
            ExplainedRecommendation(
                citation=ProductCitation(
                    product_id=candidate.product_id,
                    slug=candidate.slug,
                    title=candidate.title,
                    price=candidate.price,
                    store_name=store_name,
                    reason=reason_text,
                ),
                reasons=reasons,
                summary_line=summary_line,
            )
        )

    return explained


def suggest_follow_up_prompts(
    nlu: NLUAnalysis,
    candidates: Sequence[CandidateProduct],
) -> list[str]:
    """Generate helpful, non-repetitive follow-up suggestions for the chat UI."""
    prompts: list[str] = []
    if len(candidates) >= 2 and nlu.primary_intent != "compare":
        prompts.append("Compare the top two options")
    if candidates and nlu.primary_intent != "buy_timing":
        prompts.append(f"Should I buy {candidates[0].title} now or wait?")
    if candidates:
        prompts.append("Show cheaper alternatives")
    return prompts[:3]

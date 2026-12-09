"""Conversational shopping assistant with budget extraction and explainable advice."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from decimal import Decimal

from pricepilot_ai.recommendations.recommender import (
    CandidateProduct,
    RankedRecommendation,
    recommend_products,
)

_BUDGET_RE = re.compile(
    r"(?:under|below|max|less than|around|up to|budget(?:\s+of)?)\s*\$?\s*(\d+(?:\.\d{1,2})?)",
    re.IGNORECASE,
)


@dataclass(frozen=True, slots=True)
class ParsedShoppingQuery:
    """Structured intent extracted from a natural-language shopping message."""

    raw_query: str
    max_budget: Decimal | None
    intent: str


@dataclass(frozen=True, slots=True)
class AssistantReply:
    """Conversational shopping assistant response with recommended products."""

    message: str
    parsed_budget: Decimal | None
    intent: str
    recommendations: list[RankedRecommendation] = field(default_factory=list)


def parse_shopping_query(message: str) -> ParsedShoppingQuery:
    """Extract budget limit and shopping intent from natural-language input."""
    budget_match = _BUDGET_RE.search(message)
    max_budget = Decimal(budget_match.group(1)) if budget_match else None

    lowered = message.lower()
    if any(word in lowered for word in ("compare", "versus", "vs")):
        intent = "compare"
    elif any(word in lowered for word in ("wait", "buy now", "drop", "forecast", "timing")):
        intent = "buy_timing"
    else:
        intent = "discover"

    return ParsedShoppingQuery(
        raw_query=message.strip(),
        max_budget=max_budget,
        intent=intent,
    )


def generate_shopping_reply(
    message: str,
    candidates: list[CandidateProduct],
    *,
    preferred_categories: set[str] | None = None,
) -> AssistantReply:
    """Generate a natural, budget-aware shopping response from catalog candidates."""
    parsed = parse_shopping_query(message)
    recs = recommend_products(
        candidates,
        query=parsed.raw_query,
        max_budget=parsed.max_budget,
        preferred_categories=preferred_categories,
        limit=3,
    )

    if not recs:
        if parsed.max_budget is not None:
            text = (
                f"I didn't find any in-stock products under ${parsed.max_budget} matching that "
                "request yet. Try raising your budget slightly or broadening your keywords."
            )
        else:
            text = (
                "I couldn't find a close match in the current catalog yet. Try asking about "
                "headphones, laptops, or monitors, or sync the simulated catalog first."
            )
        return AssistantReply(
            message=text,
            parsed_budget=parsed.max_budget,
            intent=parsed.intent,
            recommendations=[],
        )

    top = recs[0]
    budget_note = f" under ${parsed.max_budget}" if parsed.max_budget is not None else ""
    if parsed.intent == "compare":
        reply_text = (
            f"Here are the strongest options{budget_note} to compare side by side. "
            f"{top.title} leads at ${top.price}."
        )
    elif parsed.intent == "buy_timing":
        reply_text = (
            f"Looking at current offers{budget_note}, {top.title} (${top.price}) is your best "
            "starting point. Open its product page to check the 14-day price forecast."
        )
    else:
        reply_text = (
            f"I found {len(recs)} solid {'option' if len(recs) == 1 else 'options'}{budget_note}. "
            f"Top pick: {top.title} at ${top.price}."
        )

    return AssistantReply(
        message=reply_text,
        parsed_budget=parsed.max_budget,
        intent=parsed.intent,
        recommendations=recs,
    )

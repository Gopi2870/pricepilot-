"""End-to-end conversational shopping agent orchestrator combining all Phase 17 stages."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field

from pricepilot_ai.recommendations.recommender import (
    CandidateProduct,
    RankedRecommendation,
    recommend_products,
)
from pricepilot_ai.shopping_agent.agent_core import AgentResponse
from pricepilot_ai.shopping_agent.budget_parser import extract_budget_constraints
from pricepilot_ai.shopping_agent.catalog_retriever import retrieve_matching_candidates
from pricepilot_ai.shopping_agent.comparison_reasoner import compare_candidates_with_reasoning
from pricepilot_ai.shopping_agent.explainer import (
    build_explainable_citations,
    suggest_follow_up_prompts,
)
from pricepilot_ai.shopping_agent.guardrails import (
    sanitize_user_query,
    validate_grounded_response,
)
from pricepilot_ai.shopping_agent.memory import (
    ConversationMemoryStore,
    merge_follow_up_constraints,
)
from pricepilot_ai.shopping_agent.nlu import analyze_shopping_message


@dataclass(frozen=True, slots=True)
class OrchestratedAgentResult:
    """Full structured result from the Phase 17 shopping agent pipeline."""

    response: AgentResponse
    comparison_summary: str | None = None
    warnings: list[str] = field(default_factory=list)


def run_conversational_agent(
    message: str,
    candidates: Sequence[CandidateProduct],
    *,
    session_id: str = "default",
    memory_store: ConversationMemoryStore | None = None,
    store_names: dict[str, str] | None = None,
    limit: int = 3,
) -> OrchestratedAgentResult:
    """Execute sanitization, NLU, budget parsing, memory merge, retrieval, and validation."""
    sanitized = sanitize_user_query(message)
    if not sanitized.is_safe:
        return OrchestratedAgentResult(
            response=AgentResponse(
                session_id=session_id,
                message=sanitized.blocked_reason or "Please rephrase your shopping question.",
                intent="blocked",
                parsed_budget=None,
                grounded=True,
            ),
            warnings=["Input blocked by safety guardrail."],
        )

    store = memory_store or ConversationMemoryStore()
    state = store.get_or_create(session_id)

    nlu = analyze_shopping_message(sanitized.sanitized_query)
    budget = extract_budget_constraints(sanitized.sanitized_query)
    merged_nlu, merged_budget, referenced_slugs = merge_follow_up_constraints(
        sanitized.sanitized_query, state, nlu, budget
    )

    if referenced_slugs:
        matched_pool = [c for c in candidates if c.slug in set(referenced_slugs)]
        matched_attrs: dict[str, list[str]] = {}
        used_flex = False
    else:
        retrieval = retrieve_matching_candidates(
            candidates, merged_nlu, merged_budget, limit=limit
        )
        matched_pool = retrieval.matches
        matched_attrs = retrieval.matched_attributes
        used_flex = retrieval.used_flex_budget

    if not matched_pool:
        budget_val = merged_budget.max_price
        no_match_msg = (
            f"I didn't find any in-stock products under ${budget_val} matching that request yet. "
            "Try raising your budget slightly or broadening your keywords."
            if budget_val is not None
            else "I couldn't find a close match in the current catalog yet. Try asking about "
            "headphones, laptops, or monitors, or sync the simulated catalog first."
        )
        store.record_turn(
            session_id,
            user_message=sanitized.sanitized_query,
            assistant_message=no_match_msg,
            nlu=merged_nlu,
            budget=merged_budget,
            recommended_slugs=[],
        )
        return OrchestratedAgentResult(
            response=AgentResponse(
                session_id=session_id,
                message=no_match_msg,
                intent=merged_nlu.primary_intent,
                parsed_budget=merged_budget.max_price,
                grounded=True,
            )
        )

    explained = build_explainable_citations(
        matched_pool,
        nlu=merged_nlu,
        budget=merged_budget,
        store_names=store_names,
        matched_attributes=matched_attrs,
    )
    citations = [item.citation for item in explained]
    ranked = recommend_products(
        list(matched_pool),
        query=sanitized.sanitized_query,
        max_budget=merged_budget.flex_max_price if used_flex else merged_budget.max_price,
        limit=limit,
    )
    if not ranked:
        ranked = [
            RankedRecommendation(
                product_id=c.product_id,
                slug=c.slug,
                title=c.title,
                price=c.price,
                score=round(c.popularity_score, 4),
                strategy="agent_retrieval",
                reason=explained[idx].citation.reason,
            )
            for idx, c in enumerate(matched_pool[:limit])
        ]

    comparison_summary: str | None = None
    top = matched_pool[0]
    budget_note = (
        f" under ${merged_budget.max_price}" if merged_budget.max_price is not None else ""
    )

    if merged_nlu.primary_intent == "compare" and len(matched_pool) >= 2:
        narrative = compare_candidates_with_reasoning(matched_pool)
        comparison_summary = narrative.summary
        reply_text = narrative.summary
    elif merged_nlu.primary_intent == "buy_timing":
        reply_text = (
            f"Looking at current offers{budget_note}, {top.title} (${top.price}) is your best "
            "starting point. Open its product page to inspect the 14-day AI price forecast."
        )
    else:
        flex_note = " (including options slightly above your target)" if used_flex else ""
        reply_text = (
            f"I found {len(matched_pool)} solid {'option' if len(matched_pool) == 1 else 'options'}"
            f"{budget_note}{flex_note}. Top pick: {top.title} at ${top.price}."
        )

    follow_ups = suggest_follow_up_prompts(merged_nlu, matched_pool)
    raw_response = AgentResponse(
        session_id=session_id,
        message=reply_text,
        intent=merged_nlu.primary_intent,
        parsed_budget=merged_budget.max_price,
        recommendations=ranked,
        citations=citations,
        follow_up_prompts=follow_ups,
        grounded=True,
    )
    validated = validate_grounded_response(raw_response, candidates)
    final_response = validated.validated_response or raw_response

    store.record_turn(
        session_id,
        user_message=sanitized.sanitized_query,
        assistant_message=final_response.message,
        nlu=merged_nlu,
        budget=merged_budget,
        recommended_slugs=[c.slug for c in matched_pool],
    )
    return OrchestratedAgentResult(
        response=final_response,
        comparison_summary=comparison_summary,
        warnings=validated.violations,
    )

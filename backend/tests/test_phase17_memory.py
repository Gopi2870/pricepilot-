"""Tests for Phase 17 PR #47: multi-turn conversation memory."""

from decimal import Decimal

from pricepilot_ai.shopping_agent.budget_parser import extract_budget_constraints
from pricepilot_ai.shopping_agent.memory import (
    ConversationMemoryStore,
    merge_follow_up_constraints,
)
from pricepilot_ai.shopping_agent.nlu import analyze_shopping_message


def test_memory_carries_over_category_and_tightens_budget_on_cheaper_followup() -> None:
    store = ConversationMemoryStore()
    q1 = "Find Sony headphones under $400"
    nlu1 = analyze_shopping_message(q1)
    budget1 = extract_budget_constraints(q1)
    store.record_turn(
        "sess-42",
        user_message=q1,
        assistant_message="Top pick: Sony WH-1000XM5.",
        nlu=nlu1,
        budget=budget1,
        recommended_slugs=["sony-wh-1000xm5", "anker-q45"],
    )

    state = store.get_or_create("sess-42")
    q2 = "What about cheaper ones?"
    nlu2 = analyze_shopping_message(q2)
    budget2 = extract_budget_constraints(q2)
    merged_nlu, merged_budget, _refs = merge_follow_up_constraints(q2, state, nlu2, budget2)

    assert "headphones" in merged_nlu.categories
    assert merged_budget.max_price == Decimal("320.00")

    q3 = "Compare the top two"
    nlu3 = analyze_shopping_message(q3)
    budget3 = extract_budget_constraints(q3)
    _, _, refs = merge_follow_up_constraints(q3, state, nlu3, budget3)
    assert refs == ["sony-wh-1000xm5", "anker-q45"]

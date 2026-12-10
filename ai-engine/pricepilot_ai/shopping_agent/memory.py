"""Context-aware multi-turn conversation memory and follow-up resolution."""

from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass, field
from decimal import Decimal

from pricepilot_ai.shopping_agent.agent_core import AgentMessage
from pricepilot_ai.shopping_agent.budget_parser import BudgetConstraints
from pricepilot_ai.shopping_agent.nlu import NLUAnalysis


@dataclass(slots=True)
class ConversationState:
    """Mutable state tracked across turns for a shopping session."""

    session_id: str
    messages: list[AgentMessage] = field(default_factory=list)
    active_categories: list[str] = field(default_factory=list)
    active_brands: list[str] = field(default_factory=list)
    active_budget: BudgetConstraints | None = None
    last_recommended_slugs: list[str] = field(default_factory=list)


class ConversationMemoryStore:
    """Bounded LRU session store for multi-turn shopping conversations."""

    def __init__(self, *, max_sessions: int = 500, max_messages_per_session: int = 30) -> None:
        self._max_sessions = max_sessions
        self._max_messages = max_messages_per_session
        self._sessions: OrderedDict[str, ConversationState] = OrderedDict()

    def get_or_create(self, session_id: str) -> ConversationState:
        """Retrieve an existing session state or initialize a new one."""
        if session_id in self._sessions:
            self._sessions.move_to_end(session_id)
            return self._sessions[session_id]

        state = ConversationState(session_id=session_id)
        self._sessions[session_id] = state
        while len(self._sessions) > self._max_sessions:
            self._sessions.popitem(last=False)
        return state

    def record_turn(
        self,
        session_id: str,
        *,
        user_message: str,
        assistant_message: str,
        nlu: NLUAnalysis,
        budget: BudgetConstraints,
        recommended_slugs: list[str],
    ) -> ConversationState:
        """Persist user/assistant messages and update active slot memory."""
        state = self.get_or_create(session_id)
        state.messages.append(AgentMessage(role="user", content=user_message))
        state.messages.append(AgentMessage(role="assistant", content=assistant_message))
        if len(state.messages) > self._max_messages:
            state.messages = state.messages[-self._max_messages :]

        if nlu.categories:
            state.active_categories = list(nlu.categories)
        if nlu.brands:
            state.active_brands = list(nlu.brands)
        if budget.max_price is not None or budget.min_price is not None:
            state.active_budget = budget
        if recommended_slugs:
            state.last_recommended_slugs = list(recommended_slugs)
        return state


def merge_follow_up_constraints(
    message: str,
    state: ConversationState,
    nlu: NLUAnalysis,
    budget: BudgetConstraints,
) -> tuple[NLUAnalysis, BudgetConstraints, list[str]]:
    """Carry over prior categories, brands, and budget when resolving follow-ups."""
    lowered = message.lower()
    should_carry = nlu.is_follow_up or (
        not nlu.categories and not nlu.brands and bool(state.active_categories)
    )

    merged_categories = nlu.categories or (
        list(state.active_categories) if should_carry else []
    )
    merged_brands = nlu.brands or (
        list(state.active_brands) if should_carry and not nlu.categories else []
    )

    merged_budget = budget
    if budget.max_price is None and budget.min_price is None and state.active_budget is not None:
        merged_budget = state.active_budget

    if "cheaper" in lowered and merged_budget.max_price is not None and budget.max_price is None:
        tightened = (merged_budget.max_price * Decimal("0.80")).quantize(Decimal("0.01"))
        merged_budget = BudgetConstraints(
            min_price=merged_budget.min_price,
            max_price=tightened,
            target_price=tightened,
            flex_max_price=(tightened * Decimal("1.08")).quantize(Decimal("0.01")),
            min_discount_percent=merged_budget.min_discount_percent,
            is_strict=merged_budget.is_strict,
        )

    referenced_slugs: list[str] = []
    if any(phrase in lowered for phrase in ("top two", "those", "them", "both")):
        referenced_slugs = list(state.last_recommended_slugs[:2])

    merged_nlu = NLUAnalysis(
        raw_query=nlu.raw_query,
        primary_intent=nlu.primary_intent,
        secondary_intents=nlu.secondary_intents,
        categories=merged_categories,
        brands=merged_brands,
        attributes=nlu.attributes,
        urgency=nlu.urgency,
        is_follow_up=nlu.is_follow_up,
        keywords=nlu.keywords,
    )
    return merged_nlu, merged_budget, referenced_slugs

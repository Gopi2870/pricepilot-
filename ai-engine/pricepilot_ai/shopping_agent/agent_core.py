"""Core architecture and session contracts for the AI Shopping Assistant."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal
from typing import Literal

from pricepilot_ai.recommendations.recommender import CandidateProduct, RankedRecommendation

AgentRole = Literal["user", "assistant", "system"]


@dataclass(frozen=True, slots=True)
class AgentMessage:
    """Single message in a shopping assistant conversation."""

    role: AgentRole
    content: str
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))


@dataclass(frozen=True, slots=True)
class ProductCitation:
    """Grounded reference to an actual catalog product and offer."""

    product_id: str
    slug: str
    title: str
    price: Decimal
    store_name: str | None = None
    reason: str = ""


@dataclass(frozen=True, slots=True)
class AgentContext:
    """Immutable snapshot passed between shopping assistant pipeline stages."""

    session_id: str
    user_query: str
    candidates: tuple[CandidateProduct, ...]
    history: tuple[AgentMessage, ...] = ()
    preferred_categories: frozenset[str] = frozenset()
    active_budget: Decimal | None = None
    active_intent: str = "discover"
    selected_slugs: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class AgentResponse:
    """Final structured output produced by the shopping assistant pipeline."""

    session_id: str
    message: str
    intent: str
    parsed_budget: Decimal | None
    recommendations: list[RankedRecommendation] = field(default_factory=list)
    citations: list[ProductCitation] = field(default_factory=list)
    follow_up_prompts: list[str] = field(default_factory=list)
    grounded: bool = True


StageHook = Callable[[AgentContext], AgentContext]


class ShoppingAgentPipeline:
    """Composable multi-stage shopping assistant orchestrator."""

    def __init__(self, hooks: Sequence[StageHook] | None = None) -> None:
        self._hooks: list[StageHook] = list(hooks or [])

    def register_hook(self, hook: StageHook) -> None:
        """Append a pre-processing or enrichment stage hook."""
        self._hooks.append(hook)

    def run(
        self,
        context: AgentContext,
        responder: Callable[[AgentContext], AgentResponse],
    ) -> AgentResponse:
        """Execute all registered context stages and synthesize the final response."""
        current = context
        for hook in self._hooks:
            current = hook(current)
        return responder(current)

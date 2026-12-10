"""Tests for Phase 17 PR #41: shopping agent architecture and session contracts."""

from decimal import Decimal

from pricepilot_ai.recommendations.recommender import CandidateProduct
from pricepilot_ai.shopping_agent.agent_core import (
    AgentContext,
    AgentMessage,
    AgentResponse,
    ProductCitation,
    ShoppingAgentPipeline,
)


def test_shopping_agent_pipeline_runs_hooks_and_synthesizes_response() -> None:
    candidate = CandidateProduct(
        product_id="p1",
        slug="sony-wh-1000xm5",
        title="Sony WH-1000XM5",
        brand="Sony",
        category="Headphones",
        price=Decimal("299.00"),
        discount_percent=15.0,
        popularity_score=0.9,
        specs={"battery_hours": "30h"},
    )
    ctx = AgentContext(
        session_id="sess-1",
        user_query="Find noise cancelling headphones under $350",
        candidates=(candidate,),
        history=(AgentMessage(role="user", content="Hi"),),
    )

    def _enrich_budget(c: AgentContext) -> AgentContext:
        return AgentContext(
            session_id=c.session_id,
            user_query=c.user_query,
            candidates=c.candidates,
            history=c.history,
            active_budget=Decimal("350.00"),
            active_intent="discover",
        )

    def _respond(c: AgentContext) -> AgentResponse:
        top = c.candidates[0]
        return AgentResponse(
            session_id=c.session_id,
            message=f"Top match: {top.title} at ${top.price}.",
            intent=c.active_intent,
            parsed_budget=c.active_budget,
            citations=[
                ProductCitation(
                    product_id=top.product_id,
                    slug=top.slug,
                    title=top.title,
                    price=top.price,
                )
            ],
            follow_up_prompts=["Compare with Bose QC Ultra"],
        )

    pipeline = ShoppingAgentPipeline(hooks=[_enrich_budget])
    response = pipeline.run(ctx, _respond)

    assert response.session_id == "sess-1"
    assert response.parsed_budget == Decimal("350.00")
    assert response.grounded is True
    assert len(response.citations) == 1
    assert response.citations[0].slug == "sony-wh-1000xm5"

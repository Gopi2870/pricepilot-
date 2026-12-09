"""Pydantic schemas for AI shopping assistant and hybrid recommendations."""

from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel, Field


class RecommendationOut(BaseModel):
    product_id: str
    slug: str
    title: str
    price: Decimal
    score: float
    strategy: str
    reason: str


class AssistantChatRequest(BaseModel):
    message: str = Field(min_length=2, max_length=1000)


class AssistantChatResponse(BaseModel):
    message: str
    parsed_budget: Decimal | None = None
    intent: str
    recommendations: list[RecommendationOut]

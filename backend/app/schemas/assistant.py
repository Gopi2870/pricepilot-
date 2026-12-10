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


class ProductCitationOut(BaseModel):
    product_id: str
    slug: str
    title: str
    price: Decimal
    store_name: str | None = None
    reason: str = ""


class AssistantChatRequest(BaseModel):
    message: str = Field(min_length=2, max_length=1000)
    session_id: str = Field(default="default", min_length=1, max_length=120)


class AssistantChatResponse(BaseModel):
    session_id: str = "default"
    message: str
    parsed_budget: Decimal | None = None
    intent: str
    recommendations: list[RecommendationOut]
    citations: list[ProductCitationOut] = Field(default_factory=list)
    follow_up_prompts: list[str] = Field(default_factory=list)
    comparison_summary: str | None = None
    grounded: bool = True

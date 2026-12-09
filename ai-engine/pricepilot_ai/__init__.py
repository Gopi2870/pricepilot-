"""PricePilot AI/ML Engine package."""

from pricepilot_ai.discount_intelligence.analyzer import (
    DiscountAssessment,
    analyze_discount,
)
from pricepilot_ai.forecasting.forecaster import (
    ForecastResult,
    PricePoint,
    evaluate_forecast_accuracy,
    forecast_price,
)
from pricepilot_ai.recommendations.recommender import (
    CandidateProduct,
    RankedRecommendation,
    recommend_products,
)
from pricepilot_ai.shopping_agent.assistant import (
    AssistantReply,
    ParsedShoppingQuery,
    generate_shopping_reply,
    parse_shopping_query,
)

__all__ = [
    "AssistantReply",
    "CandidateProduct",
    "DiscountAssessment",
    "ForecastResult",
    "ParsedShoppingQuery",
    "PricePoint",
    "RankedRecommendation",
    "analyze_discount",
    "evaluate_forecast_accuracy",
    "forecast_price",
    "generate_shopping_reply",
    "parse_shopping_query",
    "recommend_products",
]

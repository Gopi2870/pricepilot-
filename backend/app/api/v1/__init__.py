"""API v1 router registry."""

from fastapi import APIRouter

from app.api.v1.admin import router as admin_router
from app.api.v1.assistant import router as assistant_router
from app.api.v1.auth import router as auth_router
from app.api.v1.catalog import router as catalog_router
from app.api.v1.commerce import router as commerce_router
from app.api.v1.deal_intelligence import router as deal_intelligence_router
from app.api.v1.forecasting import router as forecasting_router
from app.api.v1.intelligence import router as intelligence_router
from app.api.v1.monetization import router as monetization_router
from app.api.v1.pipelines import router as pipelines_router
from app.api.v1.product_intelligence import router as product_intelligence_router
from app.api.v1.providers import router as providers_router
from app.api.v1.recommendations import router as recommendations_router
from app.api.v1.system import router as system_router
from app.api.v1.tracking import router as tracking_router

api_v1_router = APIRouter()
api_v1_router.include_router(admin_router)
api_v1_router.include_router(assistant_router)
api_v1_router.include_router(auth_router)
api_v1_router.include_router(catalog_router)
api_v1_router.include_router(commerce_router)
api_v1_router.include_router(deal_intelligence_router)
api_v1_router.include_router(forecasting_router)
api_v1_router.include_router(intelligence_router)
api_v1_router.include_router(monetization_router)
api_v1_router.include_router(pipelines_router)
api_v1_router.include_router(product_intelligence_router)
api_v1_router.include_router(providers_router)
api_v1_router.include_router(recommendations_router)
api_v1_router.include_router(system_router)
api_v1_router.include_router(tracking_router)

__all__ = ["api_v1_router"]

"""FastAPI application entry point for PricePilot."""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Response
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import api_v1_router
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.core.metrics import metrics_registry
from app.middleware import (
    InMemoryRateLimiterMiddleware,
    RequestTimingAndIdMiddleware,
    SecurityHeadersMiddleware,
)

settings = get_settings()
configure_logging(level=settings.log_level, json_format=settings.app_env == "production")
logger = logging.getLogger("pricepilot.api")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Initialize and tear down application resources."""
    logger.info("Starting %s in %s mode", settings.app_name, settings.app_env)
    yield
    logger.info("Shutting down %s", settings.app_name)


def create_app() -> FastAPI:
    """Build and configure the FastAPI application instance."""
    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description="PricePilot Smart Shopping Assistant API",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.frontend_url],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(RequestTimingAndIdMiddleware)
    app.add_middleware(InMemoryRateLimiterMiddleware, max_requests=300, window_seconds=60)

    @app.get("/health", tags=["system"])
    async def health_check() -> dict[str, object]:
        return {
            "status": "ok",
            "service": settings.app_name,
            "environment": settings.app_env,
            "simulated_data_mode": settings.simulated_data_mode,
        }

    @app.get(f"{settings.api_v1_prefix}/health", tags=["system"])
    async def api_v1_health() -> dict[str, object]:
        return {
            "status": "ok",
            "api_version": "v1",
            "service": settings.app_name,
        }

    @app.get("/metrics", tags=["system"])
    async def prometheus_metrics() -> Response:
        return Response(
            content=metrics_registry.render_prometheus(),
            media_type="text/plain; version=0.0.4",
        )

    app.include_router(api_v1_router, prefix=settings.api_v1_prefix)

    return app


app = create_app()

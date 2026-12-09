"""System diagnostics, database/Redis readiness, and deep health check endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from redis.asyncio import from_url as redis_from_url
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.session import get_db_session

router = APIRouter(prefix="/system", tags=["system"])


@router.get("/health/deep")
async def deep_health_check(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> dict[str, object]:
    """Verify live database connectivity and optional Redis availability."""
    settings = get_settings()
    db_ok = False
    db_error: str | None = None
    try:
        await session.execute(text("SELECT 1"))
        db_ok = True
    except Exception as exc:  # noqa: BLE001
        db_error = str(exc)

    redis_status = "unconfigured"
    if settings.redis_url:
        client = redis_from_url(settings.redis_url, socket_connect_timeout=0.5, socket_timeout=0.5)
        try:
            await client.ping()
            redis_status = "ok"
        except Exception:  # noqa: BLE001
            redis_status = "unavailable"
        finally:
            await client.aclose()

    overall = "ok" if db_ok else "degraded"
    return {
        "status": overall,
        "environment": settings.app_env,
        "components": {
            "database": {"status": "ok" if db_ok else "error", "error": db_error},
            "redis": {"status": redis_status},
        },
    }

"""AI Team OS — FastAPI application entrypoint."""

from contextlib import asynccontextmanager
from typing import Any, AsyncIterator

import structlog
from fastapi import FastAPI, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.logging import setup_logging
from app.core.middleware import HTTPSRedirectMiddleware, SecurityHeadersMiddleware
from app.infrastructure.database.session import AsyncSessionLocal, engine

setup_logging()
logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    logger.info(
        "starting_ai_team_os",
        env=settings.APP_ENV,
        debug=settings.DEBUG,
        production=settings.is_production,
    )
    if settings.is_production and settings.SECRET_KEY.startswith("change-me"):
        logger.error("insecure_secret_key_in_production")
    yield
    await engine.dispose()
    logger.info("shutdown_complete")


docs_url = None if settings.is_production and not settings.DEBUG else "/docs"
redoc_url = None if settings.is_production and not settings.DEBUG else "/redoc"

app = FastAPI(
    title="AI Team OS API",
    description="Multi-agent AI workspace API for collaborative AI employees.",
    version="1.0.0",
    docs_url=docs_url,
    redoc_url=redoc_url,
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

# Order matters: outermost first when adding
app.add_middleware(SecurityHeadersMiddleware)
if settings.FORCE_HTTPS or settings.is_production:
    app.add_middleware(HTTPSRedirectMiddleware)

if settings.trusted_hosts_list != ["*"]:
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=settings.trusted_hosts_list,
    )

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept", "X-Request-ID"],
    max_age=600,
)

app.include_router(api_router, prefix="/api/v1")


@app.get("/health", tags=["Health"])
async def health() -> dict[str, str]:
    return {"status": "ok", "service": "ai-team-os", "env": settings.APP_ENV}


@app.get("/health/ready", tags=["Health"])
async def readiness() -> JSONResponse:
    """Readiness probe — verifies database connectivity."""
    checks: dict[str, Any] = {"database": "unknown"}
    ready = True
    try:
        async with AsyncSessionLocal() as session:
            await session.execute(text("SELECT 1"))
        checks["database"] = "ok"
    except Exception as exc:  # noqa: BLE001
        logger.warning("readiness_db_failed", error=str(exc))
        checks["database"] = "error"
        ready = False

    payload = {
        "status": "ready" if ready else "degraded",
        "service": "ai-team-os",
        "checks": checks,
    }
    code = status.HTTP_200_OK if ready else status.HTTP_503_SERVICE_UNAVAILABLE
    return JSONResponse(content=payload, status_code=code)

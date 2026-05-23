"""JEIP Backend — FastAPI application entry point.

This module assembles middleware, routers, exception handlers, and lifespan events.
It contains zero business logic; that lives in jeip_core and service layers.
"""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware

import jeip_core
from app.config import get_settings
from app.exception_handlers import (
    global_exception_handler,
    validation_exception_handler,
)
from app.middleware.auth import JWTValidationMiddleware
from app.middleware.rate_limiting import RateLimitMiddleware
from app.routers import (
    analytics_router,
    duplicates_router,
    metrics_router,
    scoring_router,
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Startup and shutdown logic for the FastAPI application.

    Using the lifespan context manager instead of deprecated @app.on_event
    decorators, per FastAPI >=0.109 recommendations.
    """
    settings = get_settings()
    logger.info(
        "JEIP Backend starting — version=%s, database=%s",
        jeip_core.__version__,
        # Log only the host portion of the DB URL to avoid leaking credentials.
        settings.database_url.split("@")[-1] if "@" in settings.database_url else "***",
    )
    yield
    logger.info("JEIP Backend shutting down")


def create_app() -> FastAPI:
    """Application factory.

    Returns a fully configured FastAPI instance. Using a factory rather than
    a module-level `app = FastAPI()` so tests can create isolated app
    instances with overridden dependencies.
    """
    app = FastAPI(
        title="JEIP Backend",
        description="Jira Engineering Intelligence Platform — API",
        version=jeip_core.__version__,
        lifespan=lifespan,
    )

    # CORS: allow the Forge Custom UI iframe to reach the backend.
    # In production, restrict origins to the Atlassian-hosted iframe domain.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ── Security & Traffic Control Middlewares ─────────────────────────────────
    # Starlette/FastAPI executes middleware in the reverse order of registration
    # (onion pattern). We must add JWTValidationMiddleware AFTER RateLimitMiddleware
    # so that JWT authentication runs first, injecting the validated user_id into
    # request.state before the RateLimitMiddleware processes the rate bucket.
    app.add_middleware(RateLimitMiddleware)
    app.add_middleware(JWTValidationMiddleware)

    # ── Global Exception Boundaries ────────────────────────────────────────────
    # Keeps internal traceback telemetry securely inside server logs while returning
    # structured error messages to clients.
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(Exception, global_exception_handler)

    # ── Router Registration ────────────────────────────────────────────────────
    app.include_router(scoring_router, prefix="/api/v1")
    app.include_router(duplicates_router, prefix="/api/v1")
    app.include_router(analytics_router, prefix="/api/v1")
    app.include_router(metrics_router, prefix="/api/v1")

    @app.get("/health", tags=["infrastructure"])
    async def health_check() -> dict[str, Any]:
        """Liveness probe — returns 200 if the process is running.

        Readiness checks (DB, Redis) will be added in the service layer.
        Keeping liveness simple avoids cascading restarts when a dependency
        is temporarily down.
        """
        return {
            "status": "healthy",
            "version": jeip_core.__version__,
        }

    return app


# Module-level instance for `uvicorn app.main:app`.
app: FastAPI = create_app()

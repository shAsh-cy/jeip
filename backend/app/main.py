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
    
    # ── Environment Variables Startup Validation ───────────────────────────────
    # Verify that all primary external secrets and integrations are configured.
    # Halts startup immediately to prevent mysterious downstream runtime errors.
    missing_vars = []
    if not settings.database_url:
        missing_vars.append("DATABASE_URL")
    if not settings.redis_url:
        missing_vars.append("REDIS_URL")
    if not settings.anthropic_api_key:
        missing_vars.append("ANTHROPIC_API_KEY")
    if not settings.voyage_api_key:
        missing_vars.append("VOYAGE_API_KEY")
        
    if missing_vars:
        import sys
        logger.error(
            "CRITICAL STARTUP FAILURE: Required environment variables are missing or empty!\n"
            "Missing Variables: %s\n"
            "Please ensure these are configured in your active shell or root .env file.",
            ", ".join(missing_vars)
        )
        sys.exit(1)

    # ── Graceful Degradation Architecture & Fallback Pathways ──────────────────
    # 1. PostgreSQL (pgvector):
    #    - Failure Mode: Database offline, pool exhausted, or connection lost.
    #    - Graceful Fallback: Caught inside DuplicateDetectionService. Logs telemetry
    #      and yields a DuplicateResult with an empty list (duplicates=[]), allowing the
    #      overall ticket ingestion flow to succeed without blocking the user panel.
    #
    # 2. Redis Cache:
    #    - Failure Mode: Connection refused, instance crashes, or timeouts.
    #    - Graceful Fallback: Wrapped in TicketScorer check/set catch blocks. Bypass cache
    #      lookup and fall back directly to running full evaluations (synchronous rule checks
    #      + Claude API) without throwing HTTP 500 errors to clients.
    #
    # 3. Voyage AI Embeddings:
    #    - Failure Mode: API quota exceeded, offline service, or bad token.
    #    - Graceful Fallback: Caught inside DuplicateDetectionService.find_duplicates.
    #      Logs the error and degrades gracefully by returning duplicates=[], bypassing semantic
    #      matching warnings silently while keeping issue panel loading intact.
    #
    # 4. Anthropic Claude API:
    #    - Failure Mode: API timeout, malformed JSON returned, or credentials rejected.
    #    - Graceful Fallback: Caught in TicketScorer._call_claude_safe. Aggregate scores are
    #      dynamically re-normalized from completeness metrics alone (ScoreResult total_score),
    #      while suggestions are set to None and ai_error is populated, maintaining clean panel
    #      rule rendering with a fallback warning banner.
    
    logger.info(
        "JEIP Backend starting — version=%s, database=%s",
        jeip_core.__version__,
        # Log only the host portion of the DB URL to avoid leaking credentials.
        settings.database_url.split("@")[-1] if "@" in settings.database_url else "***",
    )

    # Store session factory on app.state for dependency injection (see dependencies.py)
    from app.dependencies import build_session_factory
    app.state.session_factory = build_session_factory(settings.database_url)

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

    # CORS: restrict origins to the configured allowlist.
    # Per the Fetch spec (https://fetch.spec.whatwg.org/#http-access-control-allow-origin),
    # allow_credentials=True is incompatible with allow_origins=["*"] — browsers will
    # refuse to send credentials with a wildcard origin. We use an explicit origin list
    # and only enable credentials when specific origins are configured.
    settings = get_settings()
    has_specific_origins = settings.allowed_origins != ["*"]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=has_specific_origins,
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

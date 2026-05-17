"""JEIP Backend — FastAPI application entry point.

This module assembles middleware, routers, and lifespan events.
It contains zero business logic; that lives in jeip_core and service layers.
"""

import logging
from contextlib import asynccontextmanager
from collections.abc import AsyncIterator
from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import jeip_core
from app.config import get_settings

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

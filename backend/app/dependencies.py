"""FastAPI dependency providers.

Each function here is a single-purpose factory that FastAPI's Depends()
system calls per-request. This keeps route handlers thin — they declare
what they need, and the DI system provides it.
"""

import logging
from collections.abc import AsyncGenerator
from typing import Annotated

from fastapi import Depends, Request
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.analytics import AnalyticsService
from app.config import Settings, get_settings
from app.embeddings import DuplicateDetectionService
from app.scorer import TicketScorer
from jeip_core.cache.client import ScoreCacheClient as ConcreteScoreCacheClient
from jeip_core.cache.keys import CacheKeyBuilder
from jeip_core.embeddings import SimilaritySearcher
from jeip_core.embeddings.client import VoyageEmbeddingClient as ConcreteVoyageEmbeddingClient
from jeip_core.metrics import MetricsReporter, MetricsTracker
from jeip_core.prompts.client import ClaudeClient as ConcreteClaudeClient
from jeip_core.rules import registry as core_registry
from jeip_core.scoring import ScoreAggregator

logger = logging.getLogger(__name__)

# ── Type aliases for route handler signatures ──────────────────────────────
SettingsDep = Annotated[Settings, Depends(get_settings)]


# ── Database ───────────────────────────────────────────────────────────────

def build_session_factory(database_url: str) -> async_sessionmaker[AsyncSession]:
    """Create an async SQLAlchemy engine and session factory.

    Called once during lifespan startup. The factory is stored on app.state
    so that get_db() can retrieve it per-request without module-level globals.
    """
    engine = create_async_engine(
        database_url,
        pool_size=5,
        max_overflow=10,
        echo=False,
    )
    return async_sessionmaker(engine, expire_on_commit=False)


async def get_db(request: Request) -> AsyncGenerator[AsyncSession, None]:
    """Yield an async database session that auto-closes after the request.

    Reads the session factory from app.state, which is initialised during
    the application lifespan startup. This eliminates the module-level mutable
    global that previously caused test isolation issues.
    """
    session_factory: async_sessionmaker[AsyncSession] = request.app.state.session_factory
    async with session_factory() as session:
        yield session


async def get_redis(settings: SettingsDep) -> AsyncGenerator[Redis, None]:  # type: ignore[type-arg]
    """Yield an async Redis connection that auto-closes after the request."""
    client = Redis.from_url(
        settings.redis_url,
        decode_responses=True,
    )
    try:
        yield client
    finally:
        await client.aclose()


# ── Typed dependency aliases ───────────────────────────────────────────────
DbSessionDep = Annotated[AsyncSession, Depends(get_db)]
RedisDep = Annotated[Redis, Depends(get_redis)]  # type: ignore[type-arg]


# ── Shared client singletons ──────────────────────────────────────────────
# Voyage and Claude clients are stateless HTTP wrappers. Creating one per
# request wastes connection setup. Lazy singletons amortise that cost.

_voyage_client: ConcreteVoyageEmbeddingClient | None = None
_claude_client: ConcreteClaudeClient | None = None


async def get_voyage_client(settings: SettingsDep) -> ConcreteVoyageEmbeddingClient:
    """Return a cached singleton VoyageEmbeddingClient."""
    global _voyage_client  # noqa: PLW0603 — intentional lazy singleton
    if _voyage_client is None:
        _voyage_client = ConcreteVoyageEmbeddingClient(api_key=settings.voyage_api_key)
    return _voyage_client


async def get_claude_client(settings: SettingsDep) -> ConcreteClaudeClient:
    """Return a cached singleton ClaudeClient."""
    global _claude_client  # noqa: PLW0603 — intentional lazy singleton
    if _claude_client is None:
        _claude_client = ConcreteClaudeClient(api_key=settings.anthropic_api_key)
    return _claude_client


VoyageClientDep = Annotated[ConcreteVoyageEmbeddingClient, Depends(get_voyage_client)]
ClaudeClientDep = Annotated[ConcreteClaudeClient, Depends(get_claude_client)]


# ── Domain service providers ──────────────────────────────────────────────

async def get_scorer(
    redis: RedisDep,
    settings: SettingsDep,
    claude: ClaudeClientDep,
) -> TicketScorer:
    """Dependency injector providing a fully-configured TicketScorer concretion."""
    cache = ConcreteScoreCacheClient(
        redis_client=redis,
        key_builder=CacheKeyBuilder(),
        ttl_seconds=settings.score_cache_ttl_seconds,
    )
    return TicketScorer(
        registry=core_registry,
        aggregator=ScoreAggregator(),
        claude_client=claude,
        cache_client=cache,
    )


async def get_duplicate_service(
    db: DbSessionDep,
    voyage: VoyageClientDep,
) -> DuplicateDetectionService:
    """Dependency injector providing a fully-configured DuplicateDetectionService."""
    searcher = SimilaritySearcher(db)
    return DuplicateDetectionService(
        client=voyage,
        searcher=searcher,
    )


ScorerDep = Annotated[TicketScorer, Depends(get_scorer)]
DuplicateServiceDep = Annotated[DuplicateDetectionService, Depends(get_duplicate_service)]


# ── Analytics and Metrics providers ────────────────────────────────────────

# Module-level thread-safe singleton
_metrics_tracker = MetricsTracker()


async def get_analytics_service(
    db: DbSessionDep,
) -> AnalyticsService:
    """Dependency injector providing the project AnalyticsService concretion."""
    return AnalyticsService(db)


async def get_metrics_tracker() -> MetricsTracker:
    """Dependency injector providing the global MetricsTracker singleton."""
    return _metrics_tracker


async def get_metrics_reporter(
    tracker: Annotated[MetricsTracker, Depends(get_metrics_tracker)],
) -> MetricsReporter:
    """Dependency injector providing a MetricsReporter bound to the tracker."""
    return MetricsReporter(tracker)


AnalyticsServiceDep = Annotated[AnalyticsService, Depends(get_analytics_service)]
MetricsTrackerDep = Annotated[MetricsTracker, Depends(get_metrics_tracker)]
MetricsReporterDep = Annotated[MetricsReporter, Depends(get_metrics_reporter)]


# ── Test utilities ─────────────────────────────────────────────────────────
# FOR TEST USE ONLY. Resets cached singletons so tests get clean instances.
# This function should never be called in production code paths.

def reset_singletons_for_testing() -> None:
    """Clear all cached singleton clients. Test use only."""
    global _voyage_client, _claude_client  # noqa: PLW0603
    _voyage_client = None
    _claude_client = None

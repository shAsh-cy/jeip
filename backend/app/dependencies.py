"""FastAPI dependency providers.

Each function here is a single-purpose factory that FastAPI's Depends()
system calls per-request. This keeps route handlers thin — they declare
what they need, and the DI system provides it.
"""

from collections.abc import AsyncGenerator
from typing import Annotated

from fastapi import Depends
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import Settings, get_settings

# ── Type aliases for route handler signatures ──────────────────────────────
# Using Annotated + Depends so handlers can write `settings: SettingsDep`
# instead of `settings: Settings = Depends(get_settings)` every time.
SettingsDep = Annotated[Settings, Depends(get_settings)]


def _build_engine(database_url: str) -> async_sessionmaker[AsyncSession]:
    """Create an async SQLAlchemy engine and session factory.

    Separated from the dependency function so the engine configuration
    (pool size, echo, etc.) is defined in exactly one place.
    """
    engine = create_async_engine(
        database_url,
        # Keep the pool small for local dev; override via env in production.
        pool_size=5,
        max_overflow=10,
        echo=False,
    )
    return async_sessionmaker(engine, expire_on_commit=False)


# Lazily initialised — created on first call to get_db().
_session_factory: async_sessionmaker[AsyncSession] | None = None


async def get_db(settings: SettingsDep) -> AsyncGenerator[AsyncSession, None]:
    """Yield an async database session that auto-closes after the request.

    Uses a module-level session factory so the engine is created once,
    not per-request.
    """
    global _session_factory  # noqa: PLW0603 — intentional lazy singleton
    if _session_factory is None:
        _session_factory = _build_engine(settings.database_url)

    async with _session_factory() as session:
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


# ── Internal Package & Domain dependency providers ───────────────────────────
from typing import Annotated
from redis.asyncio import Redis as AsyncRedis
from jeip_core.rules import registry as core_registry
from jeip_core.scoring import ScoreAggregator
from jeip_core.prompts.client import ClaudeClient as ConcreteClaudeClient
from jeip_core.embeddings.client import VoyageEmbeddingClient as ConcreteVoyageEmbeddingClient
from jeip_core.cache.client import ScoreCacheClient as ConcreteScoreCacheClient
from jeip_core.cache.keys import CacheKeyBuilder
from jeip_core.embeddings import SimilaritySearcher
from app.scorer import TicketScorer
from app.embeddings import DuplicateDetectionService

# Define type-annotated dependencies
DbSessionDep = Annotated[AsyncSession, Depends(get_db)]
RedisDep = Annotated[AsyncRedis, Depends(get_redis)]  # type: ignore[type-arg]


async def get_scorer(
    redis: RedisDep,
    settings: SettingsDep,
) -> TicketScorer:
    """Dependency injector providing a fully-configured TicketScorer concretion."""
    claude = ConcreteClaudeClient(
        api_key=settings.anthropic_api_key,
    )
    embedding = ConcreteVoyageEmbeddingClient(
        api_key=settings.voyage_api_key,
    )
    cache = ConcreteScoreCacheClient(
        redis_client=redis,
        key_builder=CacheKeyBuilder(),
    )
    return TicketScorer(
        registry=core_registry,
        aggregator=ScoreAggregator(),
        claude_client=claude,
        embedding_client=embedding,
        cache_client=cache,
    )


async def get_duplicate_service(
    db: DbSessionDep,
    settings: SettingsDep,
) -> DuplicateDetectionService:
    """Dependency injector providing a fully-configured DuplicateDetectionService."""
    embedding = ConcreteVoyageEmbeddingClient(
        api_key=settings.voyage_api_key,
    )
    searcher = SimilaritySearcher(db)
    return DuplicateDetectionService(
        client=embedding,
        searcher=searcher,
    )


ScorerDep = Annotated[TicketScorer, Depends(get_scorer)]
DuplicateServiceDep = Annotated[DuplicateDetectionService, Depends(get_duplicate_service)]


# ── Analytics and Metrics providers ──────────────────────────────────────────
from app.analytics import AnalyticsService
from jeip_core.metrics import MetricsTracker, MetricsReporter

# Module-level thread-safe singleton
_metrics_tracker = MetricsTracker()


async def get_analytics_service() -> AnalyticsService:
    """Dependency injector providing the project AnalyticsService."""
    return AnalyticsService()


async def get_metrics_tracker() -> MetricsTracker:
    """Dependency injector providing the global MetricsTracker singleton."""
    return _metrics_tracker


async def get_metrics_reporter(
    tracker: Annotated[MetricsTracker, Depends(get_metrics_tracker)],
) -> MetricsReporter:
    """Dependency injector providing a MetricsReporter bound to the tracker."""
    return MetricsReporter(tracker)


AnalyticsServiceDep = Annotated[AnalyticsService, Depends(get_project_analytics_service if "get_project_analytics_service" in globals() else get_analytics_service)]
MetricsTrackerDep = Annotated[MetricsTracker, Depends(get_metrics_tracker)]
MetricsReporterDep = Annotated[MetricsReporter, Depends(get_metrics_reporter)]



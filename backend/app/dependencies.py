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

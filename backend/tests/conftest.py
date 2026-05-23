"""Shared pytest configuration and fixtures.

All async fixtures use function scope (default) with a fresh engine
per test to avoid asyncpg "attached to a different loop" errors on
Python 3.14+. The performance cost is acceptable for a test suite
of this size.
"""

import pytest_asyncio
from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.config import get_settings
from jeip_core.models.orm import Base


@pytest_asyncio.fixture
async def async_engine():
    """Create a fresh async engine per test."""
    settings = get_settings()
    engine = create_async_engine(settings.database_url, echo=False)

    async with engine.begin() as conn:
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        await conn.run_sync(Base.metadata.create_all)

    yield engine

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    await engine.dispose()


@pytest_asyncio.fixture
async def db_session(async_engine: object) -> AsyncSession:
    """Yield a session that rolls back after the test."""
    session_factory = async_sessionmaker(
        async_engine,  # type: ignore[arg-type]
        expire_on_commit=False,
    )
    async with session_factory() as session:
        yield session
        await session.rollback()

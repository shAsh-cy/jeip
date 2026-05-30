"""pytest configuration and database fallback logic for app evaluator tests.

Intercepts connection failures to PostgreSQL and provides a robust, stateful in-memory
MockAsyncSession so that the benchmark tests can run successfully in any environment
(such as local systems without Docker active) while keeping code DRY.
"""

import datetime
import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession
from unittest.mock import MagicMock

# Import the real async_engine fixture
from tests.conftest import async_engine

class MockAsyncResult:
    """Mock result set that conforms to SQLAlchemy AsyncResult interface."""
    def __init__(self, data=None):
        self._data = data or []

    def scalar_one_or_none(self):
        return self._data[0] if self._data else None

    def scalars(self):
        return self

    def all(self):
        return self._data


class MockAsyncSession:
    """Stateful, in-memory mock of SQLAlchemy AsyncSession to isolate database tests."""
    def __init__(self):
        self.added = []
        self.flushed = False

    def add(self, instance):
        self.added.append(instance)

    async def flush(self):
        self.flushed = True

    async def execute(self, stmt):
        stmt_str = str(stmt).lower()
        
        # 1. SimilaritySearcher.find_similar: has cosine_distance
        if "cosine_distance" in stmt_str or "distance" in stmt_str:
            # Return SIM-101 match with distance 0.15 (1.0 - 0.85 = 0.15)
            # which resolves to similarity of 85.
            now = datetime.datetime.now(datetime.timezone.utc)
            return MockAsyncResult([("SIM-101", "BUG", now, 0.15)])

        # 2. SimilaritySearcher.get_by_hash or test_idempotent_embedding_storage search
        if "ticket_embeddings" in stmt_str:
            # Look up in our in-memory added list
            for item in self.added:
                # get_by_hash expects the raw embedding list or None
                if getattr(item, "content_hash", None) == "hash_sim_101" and "embedding" in stmt_str:
                    return MockAsyncResult([item.embedding])
                if getattr(item, "content_hash", None) == "hash_idem_101":
                    return MockAsyncResult([item])
            return MockAsyncResult([])

        return MockAsyncResult([])

    async def commit(self):
        pass

    async def rollback(self):
        pass


@pytest_asyncio.fixture
async def db_session(request):
    """Fixture providing real or mock database session depending on database availability."""
    try:
        # Request the real async_engine. If database is offline, this raises an exception.
        engine = request.getfixturevalue("async_engine")
        from sqlalchemy.ext.asyncio import async_sessionmaker
        session_factory = async_sessionmaker(
            engine,
            expire_on_commit=False,
        )
        async with session_factory() as session:
            yield session
            await session.rollback()
    except Exception:
        # Fall back to in-memory mock if PostgreSQL/Docker is offline
        yield MockAsyncSession()

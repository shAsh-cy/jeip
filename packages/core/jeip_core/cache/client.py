"""Redis cache client implementation.

Provides structured, safe asynchronous access to Redis, managing serialization,
deserialization, and keyspace namespacing.
"""

import logging
from typing import Optional

from jeip_core.cache.keys import CacheKeyBuilder
from jeip_core.cache.ttl import SCORE_CACHE_TTL_SECONDS
from jeip_core.models import ScoreResult

logger = logging.getLogger(__name__)


class ScoreCacheClient:
    """Async Redis cache client for ticket scoring results.

    Enforces Single Responsibility: manages keyspace interactions, TTLs, and
    Pydantic serialization/deserialization.
    """

    def __init__(
        self,
        redis_client: object,
        key_builder: CacheKeyBuilder,
        ttl_seconds: int = SCORE_CACHE_TTL_SECONDS,
    ) -> None:
        """Initialise the cache client.

        Args:
            redis_client: An active async Redis connection instance (supporting get/set/delete).
            key_builder: CacheKeyBuilder instance to resolve namespaced keys.
            ttl_seconds: Time-to-live for cached entries. Defaults to SCORE_CACHE_TTL_SECONDS
                         but can be overridden via settings injection from the DI layer.
        """
        self.redis_client = redis_client
        self.key_builder = key_builder
        self._ttl_seconds = ttl_seconds

    async def get(self, content_hash: str) -> Optional[ScoreResult]:
        """Retrieve a cached ScoreResult by its content_hash.

        This method will NEVER raise an exception. Any network timeouts, key misses,
        or deserialization corruption failures are caught, logged, and return None.

        Args:
            content_hash: The idempotency hash.

        Returns:
            The parsed ScoreResult if hit, otherwise None.
        """
        key = self.key_builder.build(content_hash)
        try:
            raw_data = await self.redis_client.get(key)  # type: ignore[attr-defined]
            if raw_data is None:
                return None

            # Parse JSON back into a valid ScoreResult model
            # Handles both bytes and string payloads returned by Redis drivers
            if isinstance(raw_data, bytes):
                raw_data = raw_data.decode("utf-8")

            return ScoreResult.model_validate_json(raw_data)

        except Exception as e:
            logger.warning(
                "Redis cache lookup failed for key %s. Error: %s. Falling back to recalculation.",
                key,
                str(e),
            )
            return None

    async def set(self, content_hash: str, result: ScoreResult) -> None:
        """Store a ScoreResult in Redis indexed by its content_hash.

        Serializes the model into a JSON string and sets it with the pre-configured TTL.
        Fails silently to ensure that Redis outages do not block ticket analysis flows.

        Args:
            content_hash: The idempotency hash.
            result: The ScoreResult to cache.
        """
        key = self.key_builder.build(content_hash)
        try:
            serialized_json = result.model_dump_json()
            await self.redis_client.set(  # type: ignore[attr-defined]
                key,
                serialized_json,
                ex=self._ttl_seconds,
            )
        except Exception as e:
            logger.error("Failed to write key %s to Redis cache. Error: %s", key, str(e))

    async def invalidate(self, content_hash: str) -> None:
        """Explicitly invalidate a cached ticket result by its content_hash.

        Args:
            content_hash: The idempotency hash to invalidate.
        """
        key = self.key_builder.build(content_hash)
        try:
            await self.redis_client.delete(key)  # type: ignore[attr-defined]
        except Exception as e:
            logger.error("Failed to delete key %s from Redis. Error: %s", key, str(e))

"""Cache key builder for the JEIP platform.

Provides namespaced key generation to prevent collision between different
cache types (e.g. scores vs embeddings) in Redis.
"""


class CacheKeyBuilder:
    """Generates namespaced cache keys for Redis.

    Enforces Single Responsibility: acts as the single source of truth for cache
    namespaces and key structures.
    """

    NAMESPACE = "jeip:score"

    @staticmethod
    def build(content_hash: str) -> str:
        """Construct a namespaced Redis key for a given ticket content hash.

        Args:
            content_hash: The idempotency hash of the ticket contents.

        Returns:
            A formatted string key: "jeip:score:{content_hash}".
        """
        return f"{CacheKeyBuilder.NAMESPACE}:{content_hash}"

"""Platform metrics tracker.

Provides an in-memory, thread-safe asynchronous metrics accumulator to measure
latencies, errors, caching rates, and schema failures under concurrent loads.
"""

import asyncio
import time
from contextlib import asynccontextmanager
from typing import AsyncIterator, Dict, List


class MetricsTracker:
    """Thread-safe accumulator for platform operational and performance telemetry.

    Enforces Single Responsibility: manages thread-safe concurrent mutation of in-memory
    counters and lists, keeping reporting and ingestion isolated.
    """

    def __init__(self) -> None:
        """Initialise the metrics tracker with standard accumulators and concurrency locks."""
        self._lock = asyncio.Lock()

        # Operational counters (lock-protected)
        self.request_counts: Dict[str, int] = {}
        self.latency_samples: Dict[str, List[float]] = {}
        self.error_counts: Dict[str, int] = {}

        self.cache_hits: int = 0
        self.cache_misses: int = 0
        self.malformed_json_count: int = 0

    @asynccontextmanager
    async def track(self, operation_name: str) -> AsyncIterator[None]:
        """Async context manager to track operation duration and volume.

        Calculates duration in seconds using time.perf_counter() and increments counters.

        Args:
            operation_name: The namespace identifier of the tracked transaction.
        """
        start_time = time.perf_counter()
        try:
            yield
        finally:
            end_time = time.perf_counter()
            duration = end_time - start_time

            # Acquire lock to update metrics dictionaries thread-safely
            async with self._lock:
                self.request_counts[operation_name] = self.request_counts.get(operation_name, 0) + 1
                self.latency_samples.setdefault(operation_name, []).append(duration)

    async def increment_error(self, operation_name: str) -> None:
        """Increment the error counter for a specific operation type thread-safely.

        Args:
            operation_name: The operation key.
        """
        async with self._lock:
            self.error_counts[operation_name] = self.error_counts.get(operation_name, 0) + 1

    async def increment_cache_hit(self) -> None:
        """Increment the global cache hit counter thread-safely."""
        async with self._lock:
            self.cache_hits += 1

    async def increment_cache_miss(self) -> None:
        """Increment the global cache miss counter thread-safely."""
        async with self._lock:
            self.cache_misses += 1

    async def increment_malformed_json(self) -> None:
        """Increment the global malformed JSON parsing failures thread-safely."""
        async with self._lock:
            self.malformed_json_count += 1

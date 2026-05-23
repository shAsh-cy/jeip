"""Unit tests for the monitoring and caching subsystems.

Verifies latency tracking, thread-safe concurrent performance metrics accumulators,
reporter JSON outputs, and safe cache client lookup recoveries.
"""

import asyncio
from typing import Optional
import pytest

from jeip_core.cache import CacheKeyBuilder, ScoreCacheClient
from jeip_core.metrics import MetricsReporter, MetricsTracker
from jeip_core.models import ScoreResult


class MockRedis:
    """Mock Redis client to simulate cache misses and errors."""

    def __init__(self, should_fail: bool = False) -> None:
        self.should_fail = should_fail
        self.storage: dict[str, str] = {}

    async def get(self, key: str) -> Optional[str]:
        if self.should_fail:
            raise ConnectionError("Redis unreachable")
        return self.storage.get(key, None)

    async def set(self, key: str, value: str, ex: int) -> None:
        if self.should_fail:
            raise ConnectionError("Redis unreachable")
        self.storage[key] = value


@pytest.mark.asyncio
async def test_cache_client_get_miss() -> None:
    """ScoreCacheClient.get() must return None on a cache miss, and must NEVER raise."""
    # 1. Arrange: normal cache miss
    redis_mock = MockRedis()
    client = ScoreCacheClient(redis_mock, CacheKeyBuilder())

    # 2. Act
    result = await client.get("non_existent_content_hash")

    # 3. Assert
    assert result is None

    # 4. Act: Redis is completely dead / raises connection errors
    dead_redis = MockRedis(should_fail=True)
    dead_client = ScoreCacheClient(dead_redis, CacheKeyBuilder())
    dead_result = await dead_client.get("any_hash")

    # 5. Assert: Connection failure is caught internally and resolves to None
    assert dead_result is None


@pytest.mark.asyncio
async def test_tracker_track_latency() -> None:
    """MetricsTracker.track() must record latency samples and request counts correctly."""
    # 1. Arrange
    tracker = MetricsTracker()

    # 2. Act
    async with tracker.track("test_op"):
        await asyncio.sleep(0.02)  # Simulate short operation

    # 3. Assert
    assert tracker.request_counts["test_op"] == 1
    assert len(tracker.latency_samples["test_op"]) == 1
    assert tracker.latency_samples["test_op"][0] >= 0.02


@pytest.mark.asyncio
async def test_tracker_concurrency_thread_safety() -> None:
    """MetricsTracker must remain thread-safe under concurrent asyncio access."""
    # 1. Arrange
    tracker = MetricsTracker()
    num_tasks = 50

    # 2. Act: define a worker task
    async def worker() -> None:
        async with tracker.track("concurrent_op"):
            await asyncio.sleep(0.002)
        await tracker.increment_error("concurrent_op")

    # Run tasks concurrently using gather
    await asyncio.gather(*(worker() for _ in range(num_tasks)))

    # 3. Assert: All parallel updates must be complete and exact
    assert tracker.request_counts["concurrent_op"] == num_tasks
    assert len(tracker.latency_samples["concurrent_op"]) == num_tasks
    assert tracker.error_counts["concurrent_op"] == num_tasks


def test_reporter_report_shape() -> None:
    """MetricsReporter.report() must construct a correctly shaped metrics payload."""
    # 1. Arrange
    tracker = MetricsTracker()

    # Stub metrics values directly for calculation verification
    tracker.request_counts["op_a"] = 10
    tracker.request_counts["op_b"] = 5

    tracker.error_counts["op_a"] = 2
    tracker.error_counts["op_b"] = 0

    tracker.latency_samples["op_a"] = [0.1, 0.2, 0.15, 0.3, 0.25, 0.22, 0.18, 0.19, 0.21, 0.24]
    tracker.latency_samples["op_b"] = [0.5]

    tracker.cache_hits = 12
    tracker.cache_misses = 4
    tracker.malformed_json_count = 1

    reporter = MetricsReporter(tracker)

    # 2. Act
    report = reporter.report()

    # 3. Assert top-level keys
    assert report["total_requests"] == 15
    assert report["total_errors"] == 2
    assert report["cache_hit_rate"] == 0.75  # 12 / (12 + 4)
    assert report["cache_hits"] == 12
    assert report["cache_misses"] == 4
    assert report["malformed_json_count"] == 1

    # Assert operations breakdowns
    ops = report["operations"]
    assert "op_a" in ops
    assert "op_b" in ops

    assert ops["op_a"]["request_count"] == 10
    assert ops["op_a"]["error_count"] == 2
    # Verify average, p50 and p95 calculations
    assert ops["op_a"]["average_latency"] == pytest.approx(0.204)
    # op_a p50 is statistics.median of 10 sorted elements: average of 0.20 and 0.21 -> 0.205
    assert ops["op_a"]["p50_latency"] == pytest.approx(0.205)

    # Verify op_b fallbacks for single sample
    assert ops["op_b"]["request_count"] == 5
    assert ops["op_b"]["p50_latency"] == 0.5
    assert ops["op_b"]["p95_latency"] == 0.5

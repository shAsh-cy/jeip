"""Platform metrics reporting.

Compiles raw accumulated telemetry from in-memory metrics trackers into structured,
percentile-accurate reporting payloads suitable for standard metrics API dashboards.
"""

import statistics
from typing import Any, Dict

from jeip_core.metrics.tracker import MetricsTracker


class MetricsReporter:
    """Aggregates and formats platform performance telemetry.

    Enforces Single Responsibility: handles only the calculations of averages,
    percentiles (p50 and p95), and hit rates from raw sample lists.
    """

    def __init__(self, tracker: MetricsTracker) -> None:
        """Initialise with a MetricsTracker source instance.

        Args:
            tracker: The active MetricsTracker gathering system metrics.
        """
        self.tracker = tracker

    def report(self) -> Dict[str, Any]:
        """Compile accumulated telemetry from tracker into structured reporting dicts.

        Uses statistics.median and statistics.quantiles to resolve p50/p95 percentiles.

        Returns:
            A structured dict matching the API specifications.
        """
        # Read snapshotted copies of in-memory metrics to avoid holding locks during math
        request_counts = self.tracker.request_counts
        latency_samples = self.tracker.latency_samples
        error_counts = self.tracker.error_counts

        total_requests = sum(request_counts.values())
        total_errors = sum(error_counts.values())

        total_cache_lookups = self.tracker.cache_hits + self.tracker.cache_misses
        cache_hit_rate = 0.0
        if total_cache_lookups > 0:
            cache_hit_rate = float(self.tracker.cache_hits) / total_cache_lookups

        operations_report = {}

        # Union operations keys to cover sparse error reports or raw latency inputs
        all_ops = set(request_counts.keys()).union(latency_samples.keys())

        for op in all_ops:
            samples = latency_samples.get(op, [])
            req_count = request_counts.get(op, 0)
            err_count = error_counts.get(op, 0)

            avg_lat = 0.0
            p50_lat = 0.0
            p95_lat = 0.0

            if samples:
                avg_lat = sum(samples) / len(samples)
                if len(samples) >= 2:
                    # statistics.median computes exact p50
                    p50_lat = statistics.median(samples)
                    # statistics.quantiles(n=100) returns 99 cut-points.
                    # Index 94 matches the 95th percentile (95%).
                    p95_lat = statistics.quantiles(samples, n=100)[94]
                else:
                    # Fallback when there is only one sample point
                    p50_lat = samples[0]
                    p95_lat = samples[0]

            operations_report[op] = {
                "request_count": req_count,
                "error_count": err_count,
                "average_latency": avg_lat,
                "p50_latency": p50_lat,
                "p95_latency": p95_lat,
            }

        return {
            "total_requests": total_requests,
            "total_errors": total_errors,
            "cache_hit_rate": cache_hit_rate,
            "cache_hits": self.tracker.cache_hits,
            "cache_misses": self.tracker.cache_misses,
            "malformed_json_count": self.tracker.malformed_json_count,
            "operations": operations_report,
        }
    
    def get_tracker(self) -> MetricsTracker:
        """Accessor for direct mock configurations in tests."""
        return self.tracker

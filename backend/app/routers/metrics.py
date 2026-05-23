"""FastAPI router for platform metrics.

Exposes internal performance telemetry for monitoring and integration.
"""

import logging
from typing import Any, Dict

from fastapi import APIRouter

from app.dependencies import MetricsReporterDep

logger = logging.getLogger(__name__)

router = APIRouter(tags=["metrics"])


@router.get(
    "/metrics",
    response_model=Dict[str, Any],
    summary="Retrieve platform operational metrics and performance telemetry",
    description=(
        "Returns raw request counts, error volumes, median (p50) and tail (p95) latencies, "
        "and caching efficiency details. "
        "\n\n**Security Notice:** In production, this endpoint must be unauthenticated "
        "at the application level but locked down via firewall/VPC network routing "
        "to allow scrape access only from trusted monitoring agents (e.g., Prometheus)."
    ),
)
async def get_metrics(
    reporter: MetricsReporterDep,
) -> Dict[str, Any]:
    """Retrieve system performance telemetry.

    Serves compiled in-memory statistics assembled by the MetricsReporter.
    """
    logger.info("Serving platform metrics report")
    return reporter.report()

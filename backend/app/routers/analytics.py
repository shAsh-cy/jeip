"""FastAPI router for platform analytics.

Provides consolidated quality reporting endpoints for Jira projects.
"""

import logging

from fastapi import APIRouter

from app.dependencies import AnalyticsServiceDep, MetricsTrackerDep
from jeip_core.models import AnalyticsResult

logger = logging.getLogger(__name__)

router = APIRouter(tags=["analytics"])


@router.get(
    "/analytics/project/{project_key}",
    response_model=AnalyticsResult,
    summary="Retrieve aggregated engineering quality analytics for a Jira project",
    description="Compiles score distributions, trend lines, and aggregate failure reports.",
)
async def get_project_analytics(
    project_key: str,
    service: AnalyticsServiceDep,
    tracker: MetricsTrackerDep,
) -> AnalyticsResult:
    """Retrieve quality analytics for a project key.

    Delegates aggregation to the AnalyticsService, applying global telemetry tracking.
    """
    logger.info("Received analytics request for project: %s", project_key)

    async with tracker.track("get_project_analytics"):
        try:
            result = await service.get_project_analytics(project_key)
            return result

        except Exception as e:
            await tracker.increment_error("get_project_analytics")
            logger.error("Analytics handler encountered error for project %s: %s", project_key, str(e))
            raise e

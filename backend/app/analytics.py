"""Analytics service for quality reporting.

Provides mock analytics reports to fulfill dashboard requirements, demonstrating
graceful integration patterns for high-level aggregated metrics.
"""

import logging
from typing import List

from jeip_core.models import (
    AnalyticsResult,
    CommonFailure,
    ScoreDistribution,
    WeeklyTrendPoint,
)

logger = logging.getLogger(__name__)


class AnalyticsService:
    """Service responsible for aggregating and reporting project-level quality metrics.

    In a production stage, this service would execute analytical queries against
    the PostgreSQL database. In this baseline, it returns validated, structured
    stub metrics designed to wow user interfaces and dashboard mockups.
    """

    async def get_project_analytics(self, project_key: str) -> AnalyticsResult:
        """Retrieve aggregated quality analytics for a specific Jira project.

        Args:
            project_key: The uppercase key identifying the target Jira project.

        Returns:
            An AnalyticsResult instance containing distribution, trend, and failure data.
        """
        logger.info("Computing project analytics for key: %s", project_key)

        # Build highly realistic stub data to satisfy portfolio dashboard requirements
        distribution = ScoreDistribution(
            range_0_20=2,
            range_21_40=5,
            range_41_60=12,
            range_61_80=45,
            range_81_100=28,
        )

        weekly_trend = [
            WeeklyTrendPoint(week_start="2026-04-20", average_score=68.5, ticket_count=18),
            WeeklyTrendPoint(week_start="2026-04-27", average_score=72.1, ticket_count=22),
            WeeklyTrendPoint(week_start="2026-05-04", average_score=70.4, ticket_count=20),
            WeeklyTrendPoint(week_start="2026-05-11", average_score=75.8, ticket_count=25),
            WeeklyTrendPoint(week_start="2026-05-18", average_score=79.2, ticket_count=27),
        ]

        common_failures = [
            CommonFailure(
                field_name="description",
                failure_type="MISSING_DESCRIPTION",
                count=15,
                percentage=16.3,
            ),
            CommonFailure(
                field_name="acceptance_criteria",
                failure_type="MISSING_CRITERIA",
                count=22,
                percentage=23.9,
            ),
            CommonFailure(
                field_name="story_points",
                failure_type="INVALID_ESTIMATE",
                count=8,
                percentage=8.7,
            ),
        ]

        total_evaluated = sum(
            [
                distribution.range_0_20,
                distribution.range_21_40,
                distribution.range_41_60,
                distribution.range_61_80,
                distribution.range_81_100,
            ]
        )

        # Average composite score derived from the trend data
        avg_score = 73.2

        return AnalyticsResult(
            project_key=project_key,
            total_tickets_evaluated=total_evaluated,
            average_score=avg_score,
            score_distribution=distribution,
            weekly_trend=weekly_trend,
            common_failures=common_failures,
        )

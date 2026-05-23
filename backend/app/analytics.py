"""Analytics service for JIRA quality reporting.

Provides database aggregation algorithms querying score records and rule failures
directly using highly optimised SQLAlchemy Core explicit column selections.
"""

import logging
from datetime import datetime, timedelta, timezone
from typing import List

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncSession

from jeip_core.models import (
    AnalyticsResult,
    CommonFailure,
    ScoreDistribution,
    WeeklyTrendPoint,
)
from jeip_core.models.orm import RuleFailure, ScoreRecord

logger = logging.getLogger(__name__)


class AnalyticsService:
    """Aggregates point-in-time quality scores and rule violations from the database.

    Enforces SOLID Single Responsibility: strictly manages raw PostgreSQL query
    execution and result grouping, leaving route handling and seeding decoupled.
    """

    def __init__(self, session: AsyncSession) -> None:
        """Initialise with an active async database session context.

        Args:
            session: An active SQLAlchemy AsyncSession instance.
        """
        self.session = session

    async def get_project_analytics(self, project_key: str, period_days: int = 30) -> AnalyticsResult:
        """Query and compute aggregated quality metrics for a Jira project.

        Executes explicit column selection queries over ScoreRecord and RuleFailure
        tables, grouping by week start dates and scoring brackets.

        Args:
            project_key: The uppercase project identifier to filter.
            period_days: Historical window size in days (default: 30).

        Returns:
            An AnalyticsResult instance matching the platform domain schema.
        """
        logger.info("Computing database analytics for project: %s (last %d days)", project_key, period_days)

        # Calculate historical threshold window (timezone-naive to match DB created_at)
        threshold_date = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=period_days)

        # Query 1: Total tickets evaluated and average composite score (Explicit selection)
        avg_stmt = (
            sa.select(
                sa.func.count(ScoreRecord.id).label("total_tickets"),
                sa.func.avg(ScoreRecord.total_score).label("avg_score"),
            )
            .where(ScoreRecord.project_key == project_key)
            .where(ScoreRecord.created_at >= threshold_date)
        )
        avg_res = await self.session.execute(avg_stmt)
        avg_row = avg_res.one()
        total_tickets = avg_row.total_tickets or 0
        average_score = float(avg_row.avg_score) if avg_row.avg_score is not None else 0.0

        # Query 2: Score distribution buckets using coalesced conditional SUM cases
        dist_stmt = (
            sa.select(
                sa.func.coalesce(sa.func.sum(sa.case((ScoreRecord.total_score <= 20, 1), else_=0)), 0).label("range_0_20"),
                sa.func.coalesce(sa.func.sum(sa.case((sa.and_(ScoreRecord.total_score >= 21, ScoreRecord.total_score <= 40), 1), else_=0)), 0).label("range_21_40"),
                sa.func.coalesce(sa.func.sum(sa.case((sa.and_(ScoreRecord.total_score >= 41, ScoreRecord.total_score <= 60), 1), else_=0)), 0).label("range_41_60"),
                sa.func.coalesce(sa.func.sum(sa.case((sa.and_(ScoreRecord.total_score >= 61, ScoreRecord.total_score <= 80), 1), else_=0)), 0).label("range_61_80"),
                sa.func.coalesce(sa.func.sum(sa.case((sa.and_(ScoreRecord.total_score >= 81, ScoreRecord.total_score <= 100), 1), else_=0)), 0).label("range_81_100"),
            )
            .where(ScoreRecord.project_key == project_key)
            .where(ScoreRecord.created_at >= threshold_date)
        )
        dist_res = await self.session.execute(dist_stmt)
        dist_row = dist_res.one()
        score_distribution = ScoreDistribution(
            range_0_20=dist_row.range_0_20,
            range_21_40=dist_row.range_21_40,
            range_41_60=dist_row.range_41_60,
            range_61_80=dist_row.range_61_80,
            range_81_100=dist_row.range_81_100,
        )

        # Query 3: Weekly trend using PostgreSQL date_trunc grouped by weekstart
        week_start_expr = sa.func.date_trunc("week", ScoreRecord.created_at)
        trend_stmt = (
            sa.select(
                week_start_expr.label("week_start"),
                sa.func.avg(ScoreRecord.total_score).label("avg_score"),
                sa.func.count(ScoreRecord.id).label("ticket_count"),
            )
            .where(ScoreRecord.project_key == project_key)
            .where(ScoreRecord.created_at >= threshold_date)
            .group_by(week_start_expr)
            .order_by(week_start_expr)
        )
        trend_res = await self.session.execute(trend_stmt)
        weekly_trend = []
        for r in trend_res.all():
            weekly_trend.append(
                WeeklyTrendPoint(
                    week_start=r.week_start.date().isoformat() if hasattr(r.week_start, "date") else str(r.week_start),
                    average_score=round(float(r.avg_score), 1) if r.avg_score is not None else 0.0,
                    ticket_count=r.ticket_count,
                )
            )

        # Query 4: Ranked common failures pulled from RuleFailure
        fail_stmt = (
            sa.select(
                RuleFailure.field_name,
                RuleFailure.failure_type,
                sa.func.count(RuleFailure.id).label("count"),
            )
            .where(RuleFailure.project_key == project_key)
            .where(RuleFailure.created_at >= threshold_date)
            .group_by(RuleFailure.field_name, RuleFailure.failure_type)
            .order_by(sa.desc("count"))
            .limit(5)
        )
        fail_res = await self.session.execute(fail_stmt)
        common_failures = []
        for r in fail_res.all():
            percentage = (r.count / total_tickets * 100.0) if total_tickets > 0 else 0.0
            common_failures.append(
                CommonFailure(
                    field_name=r.field_name,
                    failure_type=r.failure_type,
                    count=r.count,
                    percentage=round(percentage, 1),
                )
            )

        return AnalyticsResult(
            project_key=project_key,
            total_tickets_evaluated=total_tickets,
            average_score=round(average_score, 1),
            score_distribution=score_distribution,
            weekly_trend=weekly_trend,
            common_failures=common_failures,
        )

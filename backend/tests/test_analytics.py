"""Integration tests for AnalyticsService.

Seeds an active database transaction with a predictable quality telemetry dataset
and asserts calculation accuracy and ranked aggregates.
"""

from datetime import datetime, timedelta, timezone
import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from app.analytics import AnalyticsService
from jeip_core.models.orm import RuleFailure, ScoreRecord


@pytest.mark.asyncio
async def test_get_project_analytics(db_session: AsyncSession) -> None:
    """Validate project analytics metrics calculations.

    Tests that:
    1. Average composite scores are calculated exactly.
    2. Distribution buckets count bands correctly.
    3. Time-series weekly trend points group records correctly by calendar week start.
    4. Common failure reasons are aggregated, mapped to percentages, and ranked descending.
    """
    # 1. Arrange: Seed known records in the DB (naive datetimes to match PostgreSQL server_default naive patterns)
    now = datetime.now(timezone.utc).replace(tzinfo=None)

    # Week 1: 2 tickets (Scores: 60, 40)
    rec1 = ScoreRecord(
        ticket_id="TEST-101",
        project_key="TEST",
        content_hash="hash_test_101",
        total_score=60,
        completeness_score=60,
        issue_type="STORY",
        ai_available=False,
        created_at=now - timedelta(days=15),
    )
    rec2 = ScoreRecord(
        ticket_id="TEST-102",
        project_key="TEST",
        content_hash="hash_test_102",
        total_score=40,
        completeness_score=40,
        issue_type="BUG",
        ai_available=False,
        created_at=now - timedelta(days=14),
    )

    # Week 2: 1 ticket (Score: 80)
    rec3 = ScoreRecord(
        ticket_id="TEST-103",
        project_key="TEST",
        content_hash="hash_test_103",
        total_score=80,
        completeness_score=80,
        issue_type="BUG",
        ai_available=False,
        created_at=now - timedelta(days=5),
    )

    db_session.add_all([rec1, rec2, rec3])
    await db_session.flush()

    # Seed RuleFailures linked to records
    fail1 = RuleFailure(
        score_record_id=rec1.id,
        field_name="acceptance_criteria",
        failure_type="MISSING_ACCEPTANCE_CRITERIA",
        issue_type="STORY",
        project_key="TEST",
        created_at=now - timedelta(days=15),
    )
    fail2 = RuleFailure(
        score_record_id=rec2.id,
        field_name="reproduction_steps",
        failure_type="MISSING_REPRODUCTION_STEPS",
        issue_type="BUG",
        project_key="TEST",
        created_at=now - timedelta(days=14),
    )
    fail3 = RuleFailure(
        score_record_id=rec3.id,
        field_name="reproduction_steps",
        failure_type="MISSING_REPRODUCTION_STEPS",
        issue_type="BUG",
        project_key="TEST",
        created_at=now - timedelta(days=5),
    )

    db_session.add_all([fail1, fail2, fail3])
    await db_session.flush()

    # 2. Act: Execute get_project_analytics over 30-day window
    service = AnalyticsService(db_session)
    result = await service.get_project_analytics(project_key="TEST", period_days=30)

    # 3. Assertions

    # Assertion A: Correct average score (60 + 40 + 80) / 3 = 60.0
    assert result.average_score == 60.0
    assert result.total_tickets_evaluated == 3

    # Assertion B: Score distribution bands
    assert result.score_distribution.range_0_20 == 0
    assert result.score_distribution.range_21_40 == 1
    assert result.score_distribution.range_41_60 == 1
    assert result.score_distribution.range_61_80 == 1
    assert result.score_distribution.range_81_100 == 0

    # Assertion C: Time-series weekly trend points count
    # rec1 and rec2 were created in the same calendar week 15/14 days ago (1 trend point)
    # rec3 was created 5 days ago (1 trend point)
    # This guarantees exactly 2 trend points.
    assert len(result.weekly_trend) == 2

    # Assertion D: Common failures sorted by count descending with correct percentages
    # MISSING_REPRODUCTION_STEPS count is 2 (66.7% rate)
    # MISSING_ACCEPTANCE_CRITERIA count is 1 (33.3% rate)
    assert len(result.common_failures) == 2

    first_failure = result.common_failures[0]
    second_failure = result.common_failures[1]

    assert first_failure.failure_type == "MISSING_REPRODUCTION_STEPS"
    assert first_failure.count == 2
    assert first_failure.percentage == 66.7

    assert second_failure.failure_type == "MISSING_ACCEPTANCE_CRITERIA"
    assert second_failure.count == 1
    assert second_failure.percentage == 33.3

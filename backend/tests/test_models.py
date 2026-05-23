"""Tests for SQLAlchemy ORM models.

Uses a real PostgreSQL instance (from docker-compose) with pgvector
because in-memory SQLite cannot emulate the Vector column type.
"""

import uuid

import pytest
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from jeip_core.models.orm import RuleFailure, ScoreRecord, TicketEmbedding


async def test_create_ticket_embedding(db_session: AsyncSession) -> None:
    """TicketEmbedding can be inserted and queried back."""
    embedding = TicketEmbedding(
        ticket_id="PROJ-101",
        project_key="PROJ",
        content_hash="abc123def456",
        embedding=[0.1] * 1024,
    )
    db_session.add(embedding)
    await db_session.flush()

    assert embedding.id is not None
    assert isinstance(embedding.id, uuid.UUID)
    assert embedding.ticket_id == "PROJ-101"
    assert embedding.created_at is not None


async def test_create_score_record_with_failures(db_session: AsyncSession) -> None:
    """ScoreRecord and RuleFailure relationship works correctly."""
    score = ScoreRecord(
        ticket_id="PROJ-102",
        project_key="PROJ",
        content_hash="hash789",
        total_score=65,
        completeness_score=80,
        clarity_score=None,
        actionability_score=None,
        reproducibility_score=None,
        specificity_score=None,
        issue_type="Bug",
        ai_available=False,
    )
    db_session.add(score)
    await db_session.flush()

    failure = RuleFailure(
        score_record_id=score.id,
        field_name="description",
        failure_type="too_short",
        issue_type="Bug",
        project_key="PROJ",
    )
    db_session.add(failure)
    await db_session.flush()

    # Verify the relationship is populated.
    await db_session.refresh(score, ["failures"])
    assert len(score.failures) == 1
    assert score.failures[0].field_name == "description"
    assert score.failures[0].score_record_id == score.id


async def test_content_hash_uniqueness(db_session: AsyncSession) -> None:
    """TicketEmbedding enforces unique content_hash constraint."""
    embedding_1 = TicketEmbedding(
        ticket_id="PROJ-201",
        project_key="PROJ",
        content_hash="unique_hash_001",
        embedding=[0.5] * 1024,
    )
    db_session.add(embedding_1)
    await db_session.flush()

    embedding_2 = TicketEmbedding(
        ticket_id="PROJ-202",
        project_key="PROJ",
        content_hash="unique_hash_001",
        embedding=[0.9] * 1024,
    )
    db_session.add(embedding_2)

    with pytest.raises(Exception):
        await db_session.flush()

    # Rollback the failed transaction so subsequent tests aren't poisoned.
    await db_session.rollback()


async def test_score_record_nullable_ai_scores(db_session: AsyncSession) -> None:
    """AI-dependent sub-scores can be NULL when Claude is unavailable."""
    score = ScoreRecord(
        ticket_id="PROJ-301",
        project_key="PROJ",
        content_hash="hash_no_ai",
        total_score=45,
        completeness_score=45,
        clarity_score=None,
        actionability_score=None,
        reproducibility_score=None,
        specificity_score=None,
        issue_type="Story",
        ai_available=False,
    )
    db_session.add(score)
    await db_session.flush()

    assert score.clarity_score is None
    assert score.ai_available is False
    assert score.total_score == 45


async def test_cascade_delete(db_session: AsyncSession) -> None:
    """Deleting a ScoreRecord cascades to its RuleFailures."""
    score = ScoreRecord(
        ticket_id="PROJ-401",
        project_key="PROJ",
        content_hash="hash_cascade",
        total_score=30,
        completeness_score=30,
        issue_type="Task",
        ai_available=False,
    )
    failure = RuleFailure(
        field_name="summary",
        failure_type="missing",
        issue_type="Task",
        project_key="PROJ",
    )
    score.failures.append(failure)
    db_session.add(score)
    await db_session.flush()

    failure_id = failure.id

    await db_session.delete(score)
    await db_session.flush()

    # The failure should be gone due to cascade="all, delete-orphan".
    deleted_failure = await db_session.get(RuleFailure, failure_id)
    assert deleted_failure is None

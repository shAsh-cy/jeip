"""ORM models for the ticket scoring domain.

Three tables capture the full scoring lifecycle:
  TicketEmbedding — vector representation of a ticket's text content
  ScoreRecord     — computed quality scores for a ticket snapshot
  RuleFailure     — individual rule violations within a score record
"""

import uuid
from datetime import datetime

from pgvector.sqlalchemy import Vector
import sqlalchemy as sa
from sqlalchemy import Boolean, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from jeip_core.models.orm.base import Base, TimestampMixin


class TicketEmbedding(TimestampMixin, Base):
    """Stores the vector embedding for a specific content snapshot of a ticket.

    content_hash is the idempotency key: if the ticket text hasn't changed
    since the last embedding, we skip recomputation. This avoids burning
    Voyage AI quota on unchanged content.
    """

    __tablename__ = "ticket_embeddings"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )
    ticket_id: Mapped[str] = mapped_column(
        String(64),
        index=True,
        nullable=False,
    )
    project_key: Mapped[str] = mapped_column(
        String(32),
        index=True,
        nullable=False,
    )
    content_hash: Mapped[str] = mapped_column(
        String(64),
        unique=True,
        index=True,
        nullable=False,
    )
    # 1024 dimensions to support voyage-3 family models.
    # voyage-3-lite uses 512 dims; the column accommodates both without
    # a migration if we upgrade models later.
    embedding: Mapped[list[float]] = mapped_column(
        Vector(1024),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        server_default=func.now(),
        nullable=False,
    )


class ScoreRecord(TimestampMixin, Base):
    """Captures a point-in-time quality score for a ticket.

    Separates total_score (always computed deterministically) from
    AI-dependent sub-scores (nullable when Claude is unavailable).
    ai_available records whether the AI service was reachable during
    scoring, enabling analysis of degraded vs. full evaluations.
    """

    __tablename__ = "score_records"

    # Composite index for analytics queries that filter by project
    # and sort by time (e.g., "score trend for PROJECT-X last 30 days").
    __table_args__ = (
        sa.Index("ix_score_records_project_created", "project_key", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )
    ticket_id: Mapped[str] = mapped_column(
        String(64),
        index=True,
        nullable=False,
    )
    project_key: Mapped[str] = mapped_column(
        String(32),
        index=True,
        nullable=False,
    )
    content_hash: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
    )
    total_score: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )
    completeness_score: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )
    # AI-dependent sub-scores are nullable because they require Claude Haiku.
    # When the AI service is down, we still return a deterministic score
    # from rule-based checks (graceful degradation).
    clarity_score: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )
    actionability_score: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )
    reproducibility_score: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )
    specificity_score: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )
    issue_type: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
    )
    ai_available: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        server_default=func.now(),
        nullable=False,
    )

    # One score record can have many rule failures.
    failures: Mapped[list["RuleFailure"]] = relationship(
        back_populates="score_record",
        cascade="all, delete-orphan",
    )


class RuleFailure(TimestampMixin, Base):
    """Records an individual rule violation found during scoring.

    Each failure is linked to a ScoreRecord so the UI can display
    which specific rules caused point deductions. Denormalised
    issue_type and project_key enable filtered analytics queries
    without joining back to ScoreRecord.
    """

    __tablename__ = "rule_failures"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )
    score_record_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("score_records.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    field_name: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
    )
    failure_type: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
    )
    # Denormalised from ScoreRecord to enable filtered analytics queries
    # (e.g., "most common failures for Bug tickets in PROJECT-X")
    # without an expensive join on large datasets.
    issue_type: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
    )
    project_key: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        server_default=func.now(),
        nullable=False,
    )

    score_record: Mapped["ScoreRecord"] = relationship(
        back_populates="failures",
    )

"""SQLAlchemy ORM models namespace.

Re-exports all database models so they are located in one clean module:
    from jeip_core.models.orm import Base, TicketEmbedding, ScoreRecord, RuleFailure
"""

from jeip_core.models.orm.base import Base, TimestampMixin
from jeip_core.models.orm.ticket import RuleFailure, ScoreRecord, TicketEmbedding

__all__ = [
    "Base",
    "TimestampMixin",
    "RuleFailure",
    "ScoreRecord",
    "TicketEmbedding",
]

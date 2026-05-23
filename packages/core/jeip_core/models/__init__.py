"""Domain models — public API for jeip_core.models.

Re-exports all ORM classes so consumers can write:
    from jeip_core.models import Base, TicketEmbedding, ScoreRecord
"""

from jeip_core.models.base import Base, TimestampMixin
from jeip_core.models.ticket import RuleFailure, ScoreRecord, TicketEmbedding

__all__ = [
    "Base",
    "TimestampMixin",
    "RuleFailure",
    "ScoreRecord",
    "TicketEmbedding",
]

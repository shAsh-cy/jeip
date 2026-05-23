"""Aggregated model imports for Alembic autogeneration.

Alembic's env.py imports `Base.metadata` from this module. All ORM models
must be imported here (even if unused in this file) so their tables are
registered in the metadata before Alembic introspects it.
"""

from jeip_core.models.orm import Base, RuleFailure, ScoreRecord, TicketEmbedding

__all__ = [
    "Base",
    "RuleFailure",
    "ScoreRecord",
    "TicketEmbedding",
]

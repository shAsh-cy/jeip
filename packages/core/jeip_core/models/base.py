"""SQLAlchemy declarative base and shared mixins.

This module is the single source of truth for the ORM foundation.
All model files import Base and mixins from here, ensuring a unified
metadata registry that Alembic can introspect for autogeneration.
"""

from datetime import datetime

from sqlalchemy import func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Declarative base for all JEIP ORM models.

    Using the SQLAlchemy 2.0 DeclarativeBase instead of the legacy
    declarative_base() factory for native type-annotation support.
    """


class TimestampMixin:
    """Adds created_at and updated_at columns to any model.

    server_default delegates timestamp generation to PostgreSQL, ensuring
    consistency regardless of application server clock skew. onupdate
    uses Python-side func.now() because PostgreSQL has no native
    ON UPDATE CURRENT_TIMESTAMP equivalent.
    """

    created_at: Mapped[datetime] = mapped_column(
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

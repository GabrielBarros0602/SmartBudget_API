"""Columns the tables share."""

from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, Identity, func
from sqlalchemy.orm import Mapped, mapped_column


class TimestampMixin:
    """Audit instants, stored as TIMESTAMPTZ in UTC (ADR-002)."""

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    # shortcut: onupdate runs only for writes through the ORM, so a raw SQL
    # UPDATE leaves this stale; move it to a trigger if anything else writes.
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class OwnedMixin:
    """A row that belongs to a user, and is deleted with it."""

    __tablename__: str

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"))

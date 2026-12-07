import enum
from datetime import datetime

from sqlalchemy import DateTime, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )


class TicketStatus(enum.StrEnum):
    ISSUED = "issued"
    CHECKED_IN = "checked_in"
    REVOKED = "revoked"


class EmailStatus(enum.StrEnum):
    PENDING = "pending"
    SENT = "sent"
    FAILED = "failed"


class ScanResult(enum.StrEnum):
    VALID = "valid"
    DUPLICATE = "duplicate"
    WRONG_EVENT = "wrong_event"
    INVALID = "invalid"
    REVOKED = "revoked"


def enum_values(enum_class: type[enum.StrEnum]) -> list[str]:
    """Store the lowercase values in the database, not the Python names."""
    return [member.value for member in enum_class]

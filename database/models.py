
from datetime import datetime, timezone

from sqlalchemy import (
    String,
    Integer,
    Float,
    Text,
    DateTime,
    ForeignKey,
    Boolean,
)

from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.connection import Base


def utc_now():
    return datetime.now(timezone.utc)


# ============================================================
# CUSTOMER MODEL
# ============================================================

class Customer(Base):

    __tablename__ = "customers"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )

    customer_name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
        index=True,
    )

    company: Mapped[str | None] = mapped_column(String(150))
    email: Mapped[str | None] = mapped_column(String(255), index=True)
    phone: Mapped[str | None] = mapped_column(String(50))

    status: Mapped[str] = mapped_column(
        String(50),
        default="New Lead",
        index=True,
    )

    acquisition_source: Mapped[str | None] = mapped_column(String(100))

    trading_markets: Mapped[str | None] = mapped_column(Text)

    plan: Mapped[str | None] = mapped_column(String(100))

    revenue: Mapped[float] = mapped_column(
        Float,
        default=0.0,
    )

    notes: Mapped[str | None] = mapped_column(Text)

    date_added: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
    )

    last_contacted: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
    )

    next_follow_up: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        index=True,
    )

    is_archived: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
    )

    activities: Mapped[list["Activity"]] = relationship(
        back_populates="customer",
        cascade="all, delete-orphan",
        order_by="Activity.created_at.desc()",
    )


# ============================================================
# CUSTOMER ACTIVITY MODEL
# ============================================================

class Activity(Base):

    __tablename__ = "activities"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )

    customer_id: Mapped[int] = mapped_column(
        ForeignKey("customers.id"),
        nullable=False,
        index=True,
    )

    activity_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    description: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
    )

    customer: Mapped["Customer"] = relationship(
        back_populates="activities",
    )

date_added: Mapped[datetime] = mapped_column(
    DateTime(timezone=True),
    default=utc_now,
)
acquisition_date: Mapped[datetime | None] = mapped_column(
    DateTime(timezone=True),
)
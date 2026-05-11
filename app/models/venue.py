from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Venue(Base):
    __tablename__ = "venues"

    venue_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str | None] = mapped_column(String(150))
    address: Mapped[str] = mapped_column(Text, nullable=False)
    city: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    latitude: Mapped[Decimal] = mapped_column(Numeric(10, 7), nullable=False)
    longitude: Mapped[Decimal] = mapped_column(Numeric(10, 7), nullable=False)
    capacity: Mapped[int] = mapped_column(nullable=False)
    price_range: Mapped[str | None] = mapped_column(String(50))

    events: Mapped[list["Event"]] = relationship(back_populates="venue")


class Event(Base):
    __tablename__ = "events"

    event_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    creator_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.user_id", ondelete="CASCADE")
    )
    venue_id: Mapped[int | None] = mapped_column(
        ForeignKey("venues.venue_id", ondelete="SET NULL"),
        index=True,
    )
    title: Mapped[str | None] = mapped_column(String(150))
    description: Mapped[str | None] = mapped_column(Text)
    event_date: Mapped[datetime | None] = mapped_column(DateTime, index=True)
    capacity: Mapped[int | None]
    rsvp_deadline: Mapped[datetime | None] = mapped_column(DateTime)

    venue: Mapped[Venue | None] = relationship(back_populates="events")
    creator: Mapped["User | None"] = relationship(back_populates="events")

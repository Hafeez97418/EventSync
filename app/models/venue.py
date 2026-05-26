from datetime import datetime
from decimal import Decimal

from sqlalchemy import Boolean, DateTime, ForeignKey, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Venue(Base):
    __tablename__ = "venues"

    venue_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.user_id", ondelete="SET NULL"),
        index=True,
    )
    name: Mapped[str | None] = mapped_column(String(150))
    address: Mapped[str] = mapped_column(Text, nullable=False)
    city: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    latitude: Mapped[Decimal] = mapped_column(Numeric(10, 7), nullable=False)
    longitude: Mapped[Decimal] = mapped_column(Numeric(10, 7), nullable=False)
    capacity: Mapped[int] = mapped_column(nullable=False)
    price_range: Mapped[str | None] = mapped_column(String(50))

    owner: Mapped["User | None"] = relationship(back_populates="venues")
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
    guests: Mapped[list["EventGuest"]] = relationship(
        back_populates="event",
        cascade="all, delete-orphan",
    )
    waitlist_entries: Mapped[list["WaitlistEntry"]] = relationship(
        back_populates="event",
        cascade="all, delete-orphan",
    )
    reminders: Mapped[list["Reminder"]] = relationship(
        back_populates="event",
        cascade="all, delete-orphan",
    )
    checkins: Mapped[list["Checkin"]] = relationship(
        back_populates="event",
        cascade="all, delete-orphan",
    )


class EventGuest(Base):
    __tablename__ = "event_guests"
    __table_args__ = (UniqueConstraint("event_id", "user_id"),)

    event_guest_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    event_id: Mapped[int | None] = mapped_column(
        ForeignKey("events.event_id", ondelete="CASCADE"),
        index=True,
    )
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.user_id", ondelete="CASCADE"),
        index=True,
    )
    rsvp_status: Mapped[str] = mapped_column(String(20), default="maybe")
    rsvp_time: Mapped[datetime | None] = mapped_column(DateTime)
    qr_token: Mapped[str | None] = mapped_column(String(255))

    event: Mapped[Event | None] = relationship(back_populates="guests")
    user: Mapped["User | None"] = relationship()


class WaitlistEntry(Base):
    __tablename__ = "waitlist"
    __table_args__ = (UniqueConstraint("event_id", "user_id"),)

    waitlist_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    event_id: Mapped[int | None] = mapped_column(
        ForeignKey("events.event_id", ondelete="CASCADE"),
        index=True,
    )
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.user_id", ondelete="CASCADE"),
        index=True,
    )
    position: Mapped[int] = mapped_column(nullable=False)
    added_at: Mapped[datetime | None] = mapped_column(DateTime)

    event: Mapped[Event | None] = relationship(back_populates="waitlist_entries")
    user: Mapped["User | None"] = relationship()


class Reminder(Base):
    __tablename__ = "reminders"

    reminder_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    event_id: Mapped[int | None] = mapped_column(
        ForeignKey("events.event_id", ondelete="CASCADE"),
        index=True,
    )
    reminder_type: Mapped[str] = mapped_column(String(20), nullable=False)
    scheduled_time: Mapped[datetime | None] = mapped_column(DateTime)
    sent: Mapped[bool] = mapped_column(Boolean, default=False)

    event: Mapped[Event | None] = relationship(back_populates="reminders")


class Checkin(Base):
    __tablename__ = "checkins"
    __table_args__ = (UniqueConstraint("event_id", "user_id"),)

    checkin_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    event_id: Mapped[int | None] = mapped_column(
        ForeignKey("events.event_id", ondelete="CASCADE"),
        index=True,
    )
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.user_id", ondelete="CASCADE"),
        index=True,
    )
    qr_token: Mapped[str | None] = mapped_column(String(255))
    checked_in: Mapped[bool] = mapped_column(Boolean, default=False)
    checkin_time: Mapped[datetime | None] = mapped_column(DateTime)

    event: Mapped[Event | None] = relationship(back_populates="checkins")
    user: Mapped["User | None"] = relationship()


class VenueRating(Base):
    __tablename__ = "venue_ratings"
    __table_args__ = (UniqueConstraint("user_id", "venue_id"),)

    rating_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.user_id", ondelete="CASCADE"),
        index=True,
    )
    venue_id: Mapped[int | None] = mapped_column(
        ForeignKey("venues.venue_id", ondelete="CASCADE"),
        index=True,
    )
    rating: Mapped[int] = mapped_column(nullable=False)
    review: Mapped[str | None] = mapped_column(Text)

    venue: Mapped[Venue | None] = relationship()
    user: Mapped["User | None"] = relationship()

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class User(Base):
    __tablename__ = "users"

    user_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    first_name: Mapped[str | None] = mapped_column(String(50))
    last_name: Mapped[str | None] = mapped_column(String(50))
    email: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    phone: Mapped[str | None] = mapped_column(String(20))
    password: Mapped[str] = mapped_column(String(255), nullable=False)

    preferences: Mapped["GuestPreference | None"] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
        uselist=False,
        lazy="selectin",
    )
    events: Mapped[list["Event"]] = relationship(
        back_populates="creator",
        cascade="all, delete-orphan",
    )
    venues: Mapped[list["Venue"]] = relationship(back_populates="owner")


class GuestPreference(Base):
    __tablename__ = "guest_preferences"

    preference_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.user_id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    preferred_city: Mapped[str | None] = mapped_column(String(100))
    max_travel_km: Mapped[int | None]
    budget_range: Mapped[str | None] = mapped_column(String(50))
    indoor_outdoor: Mapped[str | None] = mapped_column(String(20))

    user: Mapped[User] = relationship(back_populates="preferences")

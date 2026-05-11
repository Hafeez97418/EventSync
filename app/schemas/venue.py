from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field


class VenueCreate(BaseModel):
    name: str | None = Field(default=None, max_length=150)
    address: str = Field(min_length=1)
    city: str = Field(min_length=1, max_length=100)
    capacity: int = Field(gt=0)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    price_range: str | None = Field(default=None, max_length=50)


class VenueRead(VenueCreate):
    venue_id: int

    model_config = ConfigDict(from_attributes=True)


class VenueBookingConflict(BaseModel):
    event_id: int
    title: str | None
    event_date: datetime | None

    model_config = ConfigDict(from_attributes=True)


class VenueAvailability(BaseModel):
    venue_id: int
    date: date
    is_available: bool
    conflicts: list[VenueBookingConflict]


class VenueRatingCreate(BaseModel):
    rating: int = Field(ge=1, le=5)
    review: str | None = None


class VenueRatingRead(VenueRatingCreate):
    rating_id: int
    user_id: int | None
    venue_id: int | None

    model_config = ConfigDict(from_attributes=True)


class VenueReviews(BaseModel):
    venue_id: int
    average_rating: float | None
    rating_count: int
    reviews: list[VenueRatingRead]

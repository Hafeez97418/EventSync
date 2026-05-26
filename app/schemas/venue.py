from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator


class VenueCreate(BaseModel):
    name: str | None = Field(default=None, max_length=150)
    address: str = Field(min_length=1)
    city: str = Field(min_length=1, max_length=100)
    capacity: int = Field(gt=0)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    price_range: str | None = Field(default=None, max_length=50)


class VenueUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=150)
    address: str | None = Field(default=None, min_length=1)
    city: str | None = Field(default=None, min_length=1, max_length=100)
    capacity: int | None = Field(default=None, gt=0)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    price_range: str | None = Field(default=None, max_length=50)

    @model_validator(mode="after")
    def require_at_least_one_field(self):
        if not self.model_fields_set:
            raise ValueError("At least one venue field must be provided.")
        required_fields = {"address", "city", "capacity", "latitude", "longitude"}
        null_required_fields = [
            field for field in required_fields if field in self.model_fields_set and getattr(self, field) is None
        ]
        if null_required_fields:
            raise ValueError("Venue address, city, capacity, latitude, and longitude cannot be null.")
        return self


class VenueRead(VenueCreate):
    venue_id: int
    user_id: int | None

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

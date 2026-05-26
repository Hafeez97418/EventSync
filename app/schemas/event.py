from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.venue import VenueRead


class EventBase(BaseModel):
    title: str | None = Field(default=None, max_length=150)
    description: str | None = None
    event_date: datetime | None = None
    capacity: int | None = Field(default=None, gt=0)
    rsvp_deadline: datetime | None = None
    venue_id: int | None = None


class EventCreate(EventBase):
    title: str = Field(min_length=1, max_length=150)
    event_date: datetime
    venue_id: int


class EventUpdate(EventBase):
    @model_validator(mode="after")
    def require_at_least_one_field(self):
        if not self.model_fields_set:
            raise ValueError("At least one event field must be provided.")
        return self


class EventRead(EventBase):
    event_id: int
    creator_id: int | None
    venue: VenueRead | None = None

    model_config = ConfigDict(from_attributes=True)


RsvpStatus = Literal["going", "not_going", "maybe"]


class RsvpCreate(BaseModel):
    rsvp_status: RsvpStatus = "going"


class EventGuestRead(BaseModel):
    event_guest_id: int
    event_id: int | None
    user_id: int | None
    rsvp_status: RsvpStatus
    rsvp_time: datetime | None
    qr_token: str | None

    model_config = ConfigDict(from_attributes=True)


class WaitlistRead(BaseModel):
    waitlist_id: int
    event_id: int | None
    user_id: int | None
    position: int
    added_at: datetime | None

    model_config = ConfigDict(from_attributes=True)


class CheckinCreate(BaseModel):
    qr_token: str = Field(min_length=1, max_length=255)


class CheckinRead(BaseModel):
    checkin_id: int
    event_id: int | None
    user_id: int | None
    qr_token: str | None
    checked_in: bool
    checkin_time: datetime | None

    model_config = ConfigDict(from_attributes=True)


class AttendanceStats(BaseModel):
    event_id: int
    going: int
    maybe: int
    not_going: int
    checked_in: int

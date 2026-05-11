from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserRegister(BaseModel):
    first_name: str | None = Field(default=None, max_length=50)
    last_name: str | None = Field(default=None, max_length=50)
    email: str = Field(max_length=120)
    phone: str | None = Field(default=None, max_length=20)
    password: str = Field(min_length=8, max_length=72)


class UserLogin(BaseModel):
    email: str = Field(max_length=120)
    password: str = Field(min_length=1, max_length=72)


class GuestPreferenceCreate(BaseModel):
    preferred_city: str | None = Field(default=None, max_length=100)
    max_travel_km: int | None = Field(default=None, ge=0)
    budget_range: str | None = Field(default=None, max_length=50)
    indoor_outdoor: Literal["indoor", "outdoor", "both"] | None = None


class GuestPreferenceRead(GuestPreferenceCreate):
    preference_id: int

    model_config = ConfigDict(from_attributes=True)


class UserRead(BaseModel):
    user_id: int
    first_name: str | None
    last_name: str | None
    email: str
    phone: str | None

    model_config = ConfigDict(from_attributes=True)


class UserProfile(UserRead):
    preferences: GuestPreferenceRead | None = None

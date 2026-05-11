from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


ReminderType = Literal["email", "sms", "push"]


class ReminderSchedule(BaseModel):
    event_id: int
    reminder_type: ReminderType
    scheduled_time: datetime


class ReminderRead(BaseModel):
    reminder_id: int
    event_id: int | None
    reminder_type: ReminderType
    scheduled_time: datetime | None
    sent: bool

    model_config = ConfigDict(from_attributes=True)

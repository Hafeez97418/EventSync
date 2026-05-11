from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.events import ensure_event_owner, get_event_or_404
from app.api.v1.users import get_current_user
from app.core.database import get_db
from app.models import Reminder, User
from app.schemas.reminder import ReminderRead, ReminderSchedule

router = APIRouter()


@router.post("/schedule", response_model=ReminderRead, status_code=status.HTTP_201_CREATED)
async def schedule_reminder(
    payload: ReminderSchedule,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    event = await get_event_or_404(payload.event_id, db)
    ensure_event_owner(event, current_user)

    if event.event_date is not None and payload.scheduled_time > event.event_date:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Reminder cannot be scheduled after the event date.",
        )

    reminder = Reminder(
        event_id=event.event_id,
        reminder_type=payload.reminder_type,
        scheduled_time=payload.scheduled_time,
        sent=False,
    )
    db.add(reminder)
    await db.commit()
    await db.refresh(reminder)
    return reminder

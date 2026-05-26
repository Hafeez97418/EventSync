from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Reminder


def _utc_naive(value: datetime) -> datetime:
    if value.tzinfo is not None:
        return value.astimezone(timezone.utc).replace(tzinfo=None)
    return value


async def deliver_due_reminders(db: AsyncSession) -> int:
    """Mark reminders whose scheduled time has passed as sent.

    The app does not run a dedicated background queue yet, so this helper is
    called opportunistically from request handlers that need fresh notification
    state.
    """
    now = datetime.utcnow()
    result = await db.execute(
        select(Reminder).where(
            Reminder.sent.is_(False),
            Reminder.scheduled_time.is_not(None),
        )
    )
    reminders = result.scalars().all()
    for reminder in reminders:
        if reminder.scheduled_time is not None and _utc_naive(reminder.scheduled_time) <= now:
            reminder.sent = True

    if any(reminder.sent for reminder in reminders):
        await db.commit()

    return sum(1 for reminder in reminders if reminder.sent)

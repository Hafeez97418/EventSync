from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.models import Event, EventGuest, GuestPreference, Reminder, User
from app.schemas import GuestPreferenceCreate, GuestPreferenceRead, ReminderRead, UserProfile
from app.services.reminder_delivery import deliver_due_reminders
from app.utils.security import decode_access_token

router = APIRouter()
bearer_scheme = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    subject = decode_access_token(credentials.credentials)
    if subject is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
        )
    try:
        user_id = int(subject)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
        ) from None

    result = await db.execute(
        select(User)
        .options(selectinload(User.preferences))
        .where(User.user_id == user_id)
    )
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authenticated user no longer exists.",
        )
    return user


@router.get("/profile", response_model=UserProfile)
async def get_profile(current_user: User = Depends(get_current_user)):
    return current_user


@router.post(
    "/profile/preferences",
    response_model=GuestPreferenceRead,
    status_code=status.HTTP_201_CREATED,
)
async def save_preferences(
    payload: GuestPreferenceCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(GuestPreference).where(GuestPreference.user_id == current_user.user_id)
    )
    preferences = result.scalar_one_or_none()

    if preferences is None:
        preferences = GuestPreference(user_id=current_user.user_id)
        db.add(preferences)

    preferences.preferred_city = payload.preferred_city
    preferences.max_travel_km = payload.max_travel_km
    preferences.budget_range = payload.budget_range
    preferences.indoor_outdoor = payload.indoor_outdoor

    await db.commit()
    await db.refresh(preferences)
    return preferences


@router.get("/notifications", response_model=list[ReminderRead])
async def get_notifications(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await deliver_due_reminders(db)
    result = await db.execute(
        select(Reminder)
        .join(Event, Event.event_id == Reminder.event_id)
        .outerjoin(
            EventGuest,
            (EventGuest.event_id == Event.event_id)
            & (EventGuest.user_id == current_user.user_id),
        )
        .where(
            Reminder.sent.is_(True),
            or_(
                Event.creator_id == current_user.user_id,
                EventGuest.user_id == current_user.user_id,
            ),
        )
        .order_by(Reminder.scheduled_time.desc())
    )
    return result.scalars().all()

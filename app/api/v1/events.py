from datetime import datetime, time, timedelta
import secrets

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.v1.users import get_current_user
from app.core.database import get_db
from app.models import Checkin, Event, EventGuest, User, Venue, WaitlistEntry
from app.schemas.event import (
    AttendanceStats,
    CheckinCreate,
    CheckinRead,
    EventCreate,
    EventGuestRead,
    EventRead,
    EventUpdate,
    RsvpCreate,
    WaitlistRead,
)

router = APIRouter()


async def get_event_or_404(event_id: int, db: AsyncSession) -> Event:
    result = await db.execute(
        select(Event)
        .options(selectinload(Event.venue), selectinload(Event.creator))
        .where(Event.event_id == event_id)
    )
    event = result.scalar_one_or_none()
    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found.",
        )
    return event


async def get_venue_or_404(venue_id: int, db: AsyncSession) -> Venue:
    venue = await db.get(Venue, venue_id)
    if venue is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Venue not found.",
        )
    return venue


async def ensure_venue_available(
    venue_id: int,
    event_date: datetime | None,
    db: AsyncSession,
    exclude_event_id: int | None = None,
) -> None:
    if event_date is None:
        return

    start_of_day = datetime.combine(event_date.date(), time.min)
    end_of_day = start_of_day + timedelta(days=1)
    query = select(Event).where(
        Event.venue_id == venue_id,
        Event.event_date >= start_of_day,
        Event.event_date < end_of_day,
    )
    if exclude_event_id is not None:
        query = query.where(Event.event_id != exclude_event_id)

    result = await db.execute(query)
    if result.scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Venue is already booked on this date.",
        )


def ensure_event_owner(event: Event, current_user: User) -> None:
    if event.creator_id != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the event organizer can perform this action.",
        )


async def get_user_rsvp(
    event_id: int,
    user_id: int,
    db: AsyncSession,
) -> EventGuest | None:
    result = await db.execute(
        select(EventGuest).where(
            EventGuest.event_id == event_id,
            EventGuest.user_id == user_id,
        )
    )
    return result.scalar_one_or_none()


async def count_confirmed_guests(event_id: int, db: AsyncSession) -> int:
    result = await db.execute(
        select(func.count())
        .select_from(EventGuest)
        .where(
            EventGuest.event_id == event_id,
            EventGuest.rsvp_status == "going",
        )
    )
    return result.scalar_one()


async def count_rsvp_status(event_id: int, rsvp_status: str, db: AsyncSession) -> int:
    result = await db.execute(
        select(func.count())
        .select_from(EventGuest)
        .where(
            EventGuest.event_id == event_id,
            EventGuest.rsvp_status == rsvp_status,
        )
    )
    return result.scalar_one()


async def promote_next_waitlist_entry(event: Event, db: AsyncSession) -> None:
    result = await db.execute(
        select(WaitlistEntry)
        .where(WaitlistEntry.event_id == event.event_id)
        .order_by(WaitlistEntry.position)
        .limit(1)
    )
    next_entry = result.scalar_one_or_none()
    if next_entry is None or next_entry.user_id is None:
        return

    existing_rsvp = await get_user_rsvp(event.event_id, next_entry.user_id, db)
    if existing_rsvp is None:
        existing_rsvp = EventGuest(
            event_id=event.event_id,
            user_id=next_entry.user_id,
        )
        db.add(existing_rsvp)

    existing_rsvp.rsvp_status = "going"
    existing_rsvp.rsvp_time = datetime.utcnow()
    await db.delete(next_entry)
    await compact_waitlist(event.event_id, db)


async def compact_waitlist(event_id: int, db: AsyncSession) -> None:
    result = await db.execute(
        select(WaitlistEntry)
        .where(WaitlistEntry.event_id == event_id)
        .order_by(WaitlistEntry.position)
    )
    for index, entry in enumerate(result.scalars().all(), start=1):
        entry.position = index


@router.post("", response_model=EventRead, status_code=status.HTTP_201_CREATED)
async def create_event(
    payload: EventCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    venue = await get_venue_or_404(payload.venue_id, db)
    await ensure_venue_available(venue.venue_id, payload.event_date, db)

    capacity = payload.capacity if payload.capacity is not None else venue.capacity
    if capacity > venue.capacity:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Event capacity cannot exceed venue capacity.",
        )

    event = Event(
        creator_id=current_user.user_id,
        venue_id=venue.venue_id,
        title=payload.title,
        description=payload.description,
        event_date=payload.event_date,
        capacity=capacity,
        rsvp_deadline=payload.rsvp_deadline,
    )
    db.add(event)
    await db.commit()
    await db.refresh(event, attribute_names=["venue", "creator"])
    return event


@router.get("", response_model=list[EventRead])
async def list_events(
    use_preferences: bool = Query(default=True),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    query = select(Event).options(selectinload(Event.venue), selectinload(Event.creator))

    preferred_city = (
        current_user.preferences.preferred_city
        if use_preferences and current_user.preferences is not None
        else None
    )
    if preferred_city:
        query = query.join(Event.venue).where(Venue.city == preferred_city)

    result = await db.execute(query.order_by(Event.event_date))
    return result.scalars().all()


@router.get("/{event_id}", response_model=EventRead)
async def get_event(event_id: int, db: AsyncSession = Depends(get_db)):
    return await get_event_or_404(event_id, db)


@router.patch("/{event_id}", response_model=EventRead)
async def update_event(
    event_id: int,
    payload: EventUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    event = await get_event_or_404(event_id, db)
    ensure_event_owner(event, current_user)

    update_data = payload.model_dump(exclude_unset=True)
    new_venue_id = update_data.get("venue_id", event.venue_id)
    new_event_date = update_data.get("event_date", event.event_date)

    venue = None
    if new_venue_id is not None:
        venue = await get_venue_or_404(new_venue_id, db)
        await ensure_venue_available(new_venue_id, new_event_date, db, event.event_id)

    new_capacity = update_data.get("capacity", event.capacity)
    if venue is not None and new_capacity is not None and new_capacity > venue.capacity:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Event capacity cannot exceed venue capacity.",
        )

    for field, value in update_data.items():
        setattr(event, field, value)

    await db.commit()
    await db.refresh(event, attribute_names=["venue", "creator"])
    return event


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_event(
    event_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    event = await get_event_or_404(event_id, db)
    ensure_event_owner(event, current_user)

    await db.delete(event)
    await db.commit()


@router.post("/{event_id}/rsvp", response_model=EventGuestRead, status_code=status.HTTP_201_CREATED)
async def create_rsvp(
    event_id: int,
    payload: RsvpCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    event = await get_event_or_404(event_id, db)
    existing_rsvp = await get_user_rsvp(event_id, current_user.user_id, db)

    if payload.rsvp_status == "going":
        confirmed_count = await count_confirmed_guests(event_id, db)
        already_confirmed = (
            existing_rsvp is not None and existing_rsvp.rsvp_status == "going"
        )
        if event.capacity is not None and confirmed_count >= event.capacity and not already_confirmed:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Event is at capacity. Join the waitlist instead.",
            )

    if existing_rsvp is None:
        existing_rsvp = EventGuest(event_id=event.event_id, user_id=current_user.user_id)
        db.add(existing_rsvp)

    existing_rsvp.rsvp_status = payload.rsvp_status
    existing_rsvp.rsvp_time = datetime.utcnow()
    if payload.rsvp_status == "going":
        if not existing_rsvp.qr_token:
            existing_rsvp.qr_token = secrets.token_urlsafe(24)
    else:
        existing_rsvp.qr_token = None

    if payload.rsvp_status == "going":
        waitlist_result = await db.execute(
            select(WaitlistEntry).where(
                WaitlistEntry.event_id == event_id,
                WaitlistEntry.user_id == current_user.user_id,
            )
        )
        waitlist_entry = waitlist_result.scalar_one_or_none()
        if waitlist_entry is not None:
            await db.delete(waitlist_entry)
            await compact_waitlist(event_id, db)

    await db.commit()
    await db.refresh(existing_rsvp)
    return existing_rsvp


@router.get("/{event_id}/guests", response_model=list[EventGuestRead])
async def list_event_guests(
    event_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    event = await get_event_or_404(event_id, db)
    ensure_event_owner(event, current_user)

    result = await db.execute(
        select(EventGuest)
        .where(EventGuest.event_id == event_id)
        .order_by(EventGuest.rsvp_time)
    )
    return result.scalars().all()


@router.post("/{event_id}/waitlist", response_model=WaitlistRead, status_code=status.HTTP_201_CREATED)
async def join_waitlist(
    event_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    event = await get_event_or_404(event_id, db)
    confirmed_count = await count_confirmed_guests(event_id, db)
    if event.capacity is not None and confirmed_count < event.capacity:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Event still has available capacity. RSVP instead.",
        )

    existing_rsvp = await get_user_rsvp(event_id, current_user.user_id, db)
    if existing_rsvp is not None and existing_rsvp.rsvp_status == "going":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User already has a confirmed RSVP.",
        )

    existing_waitlist = await db.execute(
        select(WaitlistEntry).where(
            WaitlistEntry.event_id == event_id,
            WaitlistEntry.user_id == current_user.user_id,
        )
    )
    if existing_waitlist.scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User is already on the waitlist.",
        )

    position_result = await db.execute(
        select(func.coalesce(func.max(WaitlistEntry.position), 0)).where(
            WaitlistEntry.event_id == event_id
        )
    )
    position = position_result.scalar_one() + 1
    waitlist_entry = WaitlistEntry(
        event_id=event_id,
        user_id=current_user.user_id,
        position=position,
        added_at=datetime.utcnow(),
    )
    db.add(waitlist_entry)
    await db.commit()
    await db.refresh(waitlist_entry)
    return waitlist_entry


@router.delete("/{event_id}/rsvp", status_code=status.HTTP_204_NO_CONTENT)
async def cancel_rsvp(
    event_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    event = await get_event_or_404(event_id, db)
    rsvp = await get_user_rsvp(event_id, current_user.user_id, db)
    if rsvp is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="RSVP not found.",
        )

    was_confirmed = rsvp.rsvp_status == "going"
    await db.delete(rsvp)
    if was_confirmed:
        await promote_next_waitlist_entry(event, db)

    await db.commit()


@router.post("/{event_id}/checkin", response_model=CheckinRead, status_code=status.HTTP_201_CREATED)
async def check_in_guest(
    event_id: int,
    payload: CheckinCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    event = await get_event_or_404(event_id, db)
    ensure_event_owner(event, current_user)

    result = await db.execute(
        select(EventGuest).where(
            EventGuest.event_id == event.event_id,
            EventGuest.qr_token == payload.qr_token,
        )
    )
    rsvp = result.scalar_one_or_none()
    if rsvp is None or rsvp.rsvp_status != "going":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No confirmed guest matches that QR token.",
        )

    result = await db.execute(
        select(Checkin).where(
            Checkin.event_id == event.event_id,
            Checkin.user_id == rsvp.user_id,
        )
    )
    checkin = result.scalar_one_or_none()
    if checkin is None:
        checkin = Checkin(event_id=event.event_id, user_id=rsvp.user_id)
        db.add(checkin)

    checkin.qr_token = payload.qr_token
    checkin.checked_in = True
    checkin.checkin_time = datetime.utcnow()

    await db.commit()
    await db.refresh(checkin)
    return checkin


@router.get("/{event_id}/attendance", response_model=AttendanceStats)
async def get_attendance(
    event_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    event = await get_event_or_404(event_id, db)
    ensure_event_owner(event, current_user)

    checked_in_result = await db.execute(
        select(func.count())
        .select_from(Checkin)
        .where(Checkin.event_id == event_id, Checkin.checked_in.is_(True))
    )
    return AttendanceStats(
        event_id=event_id,
        going=await count_rsvp_status(event_id, "going", db),
        maybe=await count_rsvp_status(event_id, "maybe", db),
        not_going=await count_rsvp_status(event_id, "not_going", db),
        checked_in=checked_in_result.scalar_one(),
    )

from datetime import datetime, time, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.v1.users import get_current_user
from app.core.database import get_db
from app.models import Event, User, Venue
from app.schemas.event import EventCreate, EventRead, EventUpdate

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

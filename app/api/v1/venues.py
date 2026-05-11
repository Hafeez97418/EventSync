from datetime import date, datetime, time, timedelta
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.venue import Event, Venue
from app.schemas.venue import VenueAvailability, VenueCreate, VenueRead

router = APIRouter()


@router.post("", response_model=VenueRead, status_code=status.HTTP_201_CREATED)
async def create_venue(payload: VenueCreate, db: AsyncSession = Depends(get_db)):
    venue = Venue(
        name=payload.name,
        address=payload.address,
        city=payload.city,
        capacity=payload.capacity,
        latitude=Decimal(str(payload.latitude)),
        longitude=Decimal(str(payload.longitude)),
        price_range=payload.price_range,
    )
    db.add(venue)
    await db.commit()
    await db.refresh(venue)
    return venue


@router.get("", response_model=list[VenueRead])
async def list_venues(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Venue).order_by(Venue.city, Venue.name))
    return result.scalars().all()


@router.get("/{venue_id}/availability", response_model=VenueAvailability)
async def get_venue_availability(
    venue_id: int,
    availability_date: date = Query(..., alias="date"),
    db: AsyncSession = Depends(get_db),
):
    venue = await db.get(Venue, venue_id)
    if venue is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Venue not found.",
        )

    start_of_day = datetime.combine(availability_date, time.min)
    end_of_day = start_of_day + timedelta(days=1)

    result = await db.execute(
        select(Event)
        .where(
            Event.venue_id == venue_id,
            Event.event_date >= start_of_day,
            Event.event_date < end_of_day,
        )
        .order_by(Event.event_date)
    )
    conflicts = result.scalars().all()

    return VenueAvailability(
        venue_id=venue_id,
        date=availability_date,
        is_available=len(conflicts) == 0,
        conflicts=conflicts,
    )

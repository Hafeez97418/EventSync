from datetime import date, datetime, time, timedelta
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.users import get_current_user
from app.core.database import get_db
from app.models import Event, EventGuest, User, Venue, VenueRating
from app.schemas.venue import (
    VenueAvailability,
    VenueCreate,
    VenueRatingCreate,
    VenueRatingRead,
    VenueRead,
    VenueReviews,
    VenueUpdate,
)

router = APIRouter()


def ensure_venue_owner(venue: Venue, current_user: User) -> None:
    if venue.user_id != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the venue owner can perform this action.",
        )


@router.post("", response_model=VenueRead, status_code=status.HTTP_201_CREATED)
async def create_venue(
    payload: VenueCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a venue owned by the authenticated user."""
    venue = Venue(
        user_id=current_user.user_id,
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
    """Return all venues, grouped predictably by city and then venue name."""
    result = await db.execute(select(Venue).order_by(Venue.city, Venue.name))
    return result.scalars().all()


@router.patch("/{venue_id}", response_model=VenueRead)
async def update_venue(
    venue_id: int,
    payload: VenueUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update venue details when requested by the venue owner."""
    venue = await db.get(Venue, venue_id)
    if venue is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Venue not found.",
        )
    ensure_venue_owner(venue, current_user)

    update_data = payload.model_dump(exclude_unset=True)
    if "latitude" in update_data and update_data["latitude"] is not None:
        update_data["latitude"] = Decimal(str(update_data["latitude"]))
    if "longitude" in update_data and update_data["longitude"] is not None:
        update_data["longitude"] = Decimal(str(update_data["longitude"]))

    for field, value in update_data.items():
        setattr(venue, field, value)

    await db.commit()
    await db.refresh(venue)
    return venue


@router.delete("/{venue_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_venue(
    venue_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Delete a venue when requested by the venue owner."""
    venue = await db.get(Venue, venue_id)
    if venue is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Venue not found.",
        )
    ensure_venue_owner(venue, current_user)

    await db.delete(venue)
    await db.commit()


@router.get("/{venue_id}/availability", response_model=VenueAvailability)
async def get_venue_availability(
    venue_id: int,
    availability_date: date = Query(..., alias="date"),
    db: AsyncSession = Depends(get_db),
):
    """Check whether a venue has any scheduled events on a specific date."""
    venue = await db.get(Venue, venue_id)
    if venue is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Venue not found.",
        )

    # Compare against a half-open day range so all times on the requested date
    # match, without leaking into the next day at exactly midnight.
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


@router.post("/{venue_id}/ratings", response_model=VenueRatingRead, status_code=status.HTTP_201_CREATED)
async def create_venue_rating(
    venue_id: int,
    payload: VenueRatingCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a rating after confirming the user has used this venue."""
    venue = await db.get(Venue, venue_id)
    if venue is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Venue not found.",
        )

    # A venue can be reviewed by someone who organized a completed event there
    # or attended one with a positive RSVP. The outer join allows creator-only
    # matches to pass even when there is no matching guest row.
    completed_event_result = await db.execute(
        select(Event)
        .outerjoin(
            EventGuest,
            (EventGuest.event_id == Event.event_id)
            & (EventGuest.user_id == current_user.user_id)
            & (EventGuest.rsvp_status == "going"),
        )
        .where(
            Event.venue_id == venue_id,
            Event.event_date <= datetime.utcnow(),
            or_(
                Event.creator_id == current_user.user_id,
                EventGuest.user_id == current_user.user_id,
            ),
        )
        .limit(1)
    )
    if completed_event_result.scalar_one_or_none() is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Venue can only be rated after attending or organizing an event there.",
        )

    existing_rating_result = await db.execute(
        select(VenueRating).where(
            VenueRating.user_id == current_user.user_id,
            VenueRating.venue_id == venue_id,
        )
    )
    if existing_rating_result.scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You have already rated this venue.",
        )

    rating = VenueRating(
        user_id=current_user.user_id,
        venue_id=venue_id,
        rating=payload.rating,
        review=payload.review,
    )
    db.add(rating)
    await db.commit()
    await db.refresh(rating)
    return rating


@router.get("/{venue_id}/reviews", response_model=VenueReviews)
async def get_venue_reviews(
    venue_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Return venue reviews together with aggregate rating metadata."""
    venue = await db.get(Venue, venue_id)
    if venue is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Venue not found.",
        )

    result = await db.execute(
        select(VenueRating)
        .where(VenueRating.venue_id == venue_id)
        .order_by(VenueRating.rating_id.desc())
    )
    reviews = result.scalars().all()

    # Fetch the aggregate in the database so the endpoint does not need to load
    # or iterate every rating just to compute summary values.
    average_result = await db.execute(
        select(func.avg(VenueRating.rating), func.count(VenueRating.rating_id)).where(
            VenueRating.venue_id == venue_id
        )
    )
    average_rating, rating_count = average_result.one()
    return VenueReviews(
        venue_id=venue_id,
        average_rating=float(average_rating) if average_rating is not None else None,
        rating_count=rating_count,
        reviews=reviews,
    )

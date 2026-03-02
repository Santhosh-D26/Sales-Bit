"""
Calendar Events API Router.
"""
from typing import List, Optional
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models import CalendarEvent
from ..schemas import EventCreate, EventResponse
from ..auth import get_current_user, User
from ..logging_config import setup_logger

logger = setup_logger(__name__)
router = APIRouter(prefix="/events", tags=["Calendar Events"])


@router.post("/", response_model=EventResponse, status_code=status.HTTP_201_CREATED)
async def create_event(
    event: EventCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create a new calendar event."""
    db_event = CalendarEvent(**event.model_dump())
    db.add(db_event)
    await db.flush()
    await db.refresh(db_event)
    logger.info(f"Event created: {event.name} ({event.event_type})")
    return db_event


@router.get("/", response_model=List[EventResponse])
async def list_events(
    event_type: Optional[str] = Query(None),
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List calendar events with optional filters."""
    query = select(CalendarEvent)

    if event_type:
        query = query.where(CalendarEvent.event_type == event_type)
    if start_date:
        query = query.where(CalendarEvent.start_date >= start_date)
    if end_date:
        query = query.where(CalendarEvent.end_date <= end_date)

    query = query.order_by(CalendarEvent.start_date)
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/upcoming")
async def upcoming_events(
    days: int = Query(30, ge=1, le=365),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get upcoming events within specified days."""
    from datetime import timedelta

    today = date.today()
    future = today + timedelta(days=days)

    query = (
        select(CalendarEvent)
        .where(CalendarEvent.start_date >= today, CalendarEvent.start_date <= future)
        .order_by(CalendarEvent.start_date)
    )
    result = await db.execute(query)
    events = result.scalars().all()
    return [
        {
            "id": e.id,
            "name": e.name,
            "type": e.event_type,
            "start_date": str(e.start_date),
            "end_date": str(e.end_date),
            "impact_factor": float(e.impact_factor),
            "days_until": (e.start_date - today).days,
        }
        for e in events
    ]


@router.get("/{event_id}", response_model=EventResponse)
async def get_event(
    event_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get a specific event."""
    event = await db.get(CalendarEvent, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    return event


@router.put("/{event_id}", response_model=EventResponse)
async def update_event(
    event_id: int,
    event_data: EventCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update an existing event."""
    event = await db.get(CalendarEvent, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    for key, value in event_data.model_dump().items():
        setattr(event, key, value)

    await db.flush()
    await db.refresh(event)
    logger.info(f"Event updated: id={event_id}")
    return event


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_event(
    event_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delete an event."""
    event = await db.get(CalendarEvent, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    await db.delete(event)
    logger.info(f"Event deleted: id={event_id}")

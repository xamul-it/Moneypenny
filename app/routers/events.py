"""
Event routers
"""
from fastapi import APIRouter, HTTPException, Query
from typing import Optional
from loguru import logger

from app.models import (
    CreateEventRequest,
    EventResponse,
    ListEventsResponse,
)
from app.services.nextcloud import NextcloudBridge

router = APIRouter(prefix="/events", tags=["events"])
bridge = NextcloudBridge()


@router.post("/create", status_code=201)
async def create_event(request: CreateEventRequest):
    """Create a new calendar event with title, start/end times, and optional details."""
    try:
        logger.info(f"Creating event: {request.title}")
        
        result = bridge.create_event(
            title=request.title,
            start_time=request.start_time,
            end_time=request.end_time,
            description=request.description,
            location=request.location,
            reminder_minutes_before=request.reminder_minutes_before or 15,
        )
        
        return {
            "event_id": result["event_id"],
            "status": result["status"],
            "title": result["title"],
        }
    except Exception as e:
        logger.error(f"Error creating event: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/list", response_model=ListEventsResponse)
async def list_events(
    from_date: Optional[str] = Query(None, description="From date (YYYY-MM-DD)"),
    to_date: Optional[str] = Query(None, description="To date (YYYY-MM-DD)"),
):
    """
    List all calendar events with optional date range filter.
    
    Query params:
    - from_date: Filter events from this date (YYYY-MM-DD)
    - to_date: Filter events until this date (YYYY-MM-DD)
    """
    try:
        logger.info(f"Listing events: from={from_date}, to={to_date}")
        
        events = bridge.list_events(
            from_date=from_date,
            to_date=to_date,
        )
        
        # Convert to EventResponse
        event_responses = [
            EventResponse(
                id=event["id"],
                title=event["title"],
                description=event["description"],
                start_time=event.get("start_time", ""),
                end_time=event.get("end_time", ""),
                location=event.get("location"),
                created_date=event["created_date"],
            )
            for event in events
        ]
        
        return ListEventsResponse(events=event_responses, total=len(event_responses))
    except Exception as e:
        logger.error(f"Error listing events: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/today", response_model=ListEventsResponse)
async def get_today_events():
    """Get all events for today"""
    try:
        from datetime import datetime
        today = datetime.now().date().isoformat()
        tomorrow = (datetime.now().date() + __import__('datetime').timedelta(days=1)).isoformat()
        
        events = bridge.list_events(from_date=today, to_date=tomorrow)
        
        event_responses = [
            EventResponse(
                id=event["id"],
                title=event["title"],
                description=event["description"],
                start_time=event.get("start_time", ""),
                end_time=event.get("end_time", ""),
                location=event.get("location"),
                created_date=event["created_date"],
            )
            for event in events
        ]
        
        return ListEventsResponse(events=event_responses, total=len(event_responses))
    except Exception as e:
        logger.error(f"Error getting today events: {e}")
        raise HTTPException(status_code=500, detail=str(e))

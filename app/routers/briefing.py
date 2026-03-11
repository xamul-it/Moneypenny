"""
Daily briefing router
"""
from fastapi import APIRouter, HTTPException, Query
from typing import Optional
from datetime import datetime, timedelta
from loguru import logger

from app.models import (
    DailyBriefingResponse,
    BriefingItem,
)
from app.services.nextcloud import NextcloudBridge

router = APIRouter(prefix="/briefing", tags=["briefing"])
bridge = NextcloudBridge()


def _generate_briefing_text(
    overdue_items: list,
    today_items: list,
    upcoming_items: list,
) -> str:
    """Generate natural language briefing text"""
    lines = []
    
    if overdue_items:
        lines.append(f"🔴 **Overdue ({len(overdue_items)} items)**:")
        for item in overdue_items:
            lines.append(f"  - {item['title']}")
    
    if today_items:
        lines.append(f"\n📅 **Today ({len(today_items)} items)**:")
        for item in today_items:
            lines.append(f"  - {item['title']}")
    
    if upcoming_items:
        lines.append(f"\n🔵 **Upcoming ({len(upcoming_items)} items)**:")
        for item in upcoming_items[:5]:  # Show top 5
            lines.append(f"  - {item['title']}")
    
    if not any([overdue_items, today_items, upcoming_items]):
        lines.append("✅ No tasks or events scheduled!")
    
    return "\n".join(lines)


@router.get("/daily", response_model=DailyBriefingResponse)
async def get_daily_briefing(
    date: Optional[str] = Query(None, description="Date (YYYY-MM-DD), defaults to today"),
):
    """Generate daily briefing with overdue, today, and upcoming items with summary."""
    try:
        # Parse date or use today
        if date:
            briefing_date = datetime.fromisoformat(date).date()
        else:
            briefing_date = datetime.now().date()
        
        logger.info(f"Generating daily briefing for: {briefing_date}")
        
        # Get all tasks and events
        all_tasks = bridge.list_tasks()
        all_events = bridge.list_events()
        
        overdue = []
        today = []
        upcoming = []
        
        # Categorize tasks
        for task in all_tasks:
            due_date_str = task.get("due_date")
            if not due_date_str:
                continue
            
            try:
                task_date = datetime.fromisoformat(due_date_str).date()
                
                item = BriefingItem(
                    id=task["id"],
                    title=task["title"],
                    type="task",
                    due_date=due_date_str,
                    status=task.get("status"),
                )
                
                if task_date < briefing_date:
                    overdue.append(item)
                elif task_date == briefing_date:
                    today.append(item)
                else:
                    upcoming.append(item)
            except ValueError:
                pass  # Invalid date, skip
        
        # Categorize events
        for event in all_events:
            start_time_str = event.get("start_time")
            if not start_time_str:
                continue
            
            try:
                event_datetime = datetime.fromisoformat(start_time_str)
                event_date = event_datetime.date()
                
                item = BriefingItem(
                    id=event["id"],
                    title=event["title"],
                    type="event",
                    due_date=start_time_str,
                )
                
                if event_date < briefing_date:
                    overdue.append(item)
                elif event_date == briefing_date:
                    today.append(item)
                else:
                    upcoming.append(item)
            except ValueError:
                pass  # Invalid date, skip
        
        # Sort by date
        overdue.sort(key=lambda x: x.due_date or "", reverse=True)
        today.sort(key=lambda x: x.due_date or "")
        upcoming.sort(key=lambda x: x.due_date or "")
        
        # Generate summary text
        summary_text = _generate_briefing_text(
            [item.dict() for item in overdue],
            [item.dict() for item in today],
            [item.dict() for item in upcoming],
        )
        
        return DailyBriefingResponse(
            date=briefing_date.isoformat(),
            overdue_items=overdue,
            today_items=today,
            upcoming_items=upcoming,
            summary_text=summary_text,
        )
    except Exception as e:
        logger.error(f"Error generating daily briefing: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/upcoming", response_model=DailyBriefingResponse)
async def get_upcoming_briefing(
    days: int = Query(7, ge=1, le=30, description="Number of days ahead to include"),
):
    """
    Get briefing for upcoming days.
    
    Query params:
    - days: Number of days to include (1-30, default 7)
    """
    try:
        logger.info(f"Generating upcoming briefing for {days} days")
        
        all_tasks = bridge.list_tasks()
        all_events = bridge.list_events()
        
        today = datetime.now().date()
        future_date = today + timedelta(days=days)
        
        overdue = []
        today_items = []
        upcoming = []
        
        # Categorize tasks
        for task in all_tasks:
            due_date_str = task.get("due_date")
            if not due_date_str:
                continue
            
            try:
                task_date = datetime.fromisoformat(due_date_str).date()
                
                item = BriefingItem(
                    id=task["id"],
                    title=task["title"],
                    type="task",
                    due_date=due_date_str,
                    status=task.get("status"),
                )
                
                if task_date < today:
                    overdue.append(item)
                elif task_date == today:
                    today_items.append(item)
                elif task_date <= future_date:
                    upcoming.append(item)
            except ValueError:
                pass
        
        # Categorize events
        for event in all_events:
            start_time_str = event.get("start_time")
            if not start_time_str:
                continue
            
            try:
                event_datetime = datetime.fromisoformat(start_time_str)
                event_date = event_datetime.date()
                
                item = BriefingItem(
                    id=event["id"],
                    title=event["title"],
                    type="event",
                    due_date=start_time_str,
                )
                
                if event_date < today:
                    overdue.append(item)
                elif event_date == today:
                    today_items.append(item)
                elif event_date <= future_date:
                    upcoming.append(item)
            except ValueError:
                pass
        
        # Sort
        overdue.sort(key=lambda x: x.due_date or "", reverse=True)
        today_items.sort(key=lambda x: x.due_date or "")
        upcoming.sort(key=lambda x: x.due_date or "")
        
        # Generate summary text
        summary_text = _generate_briefing_text(
            [item.dict() for item in overdue],
            [item.dict() for item in today_items],
            [item.dict() for item in upcoming],
        )
        
        return DailyBriefingResponse(
            date=today.isoformat(),
            overdue_items=overdue,
            today_items=today_items,
            upcoming_items=upcoming,
            summary_text=summary_text,
        )
    except Exception as e:
        logger.error(f"Error generating upcoming briefing: {e}")
        raise HTTPException(status_code=500, detail=str(e))

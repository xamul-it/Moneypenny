"""
Pydantic models for Moneypenny API
"""
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime, date
from enum import Enum

class ItemStatus(str, Enum):
    """Status enum for tasks"""
    NEEDS_ACTION = "NEEDS-ACTION"
    IN_PROCESS = "IN-PROCESS"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"

# ============ TASK/ITEM MODELS ============

class CaptureItemRequest(BaseModel):
    """Request model for capturing a new item"""
    title: str
    description: Optional[str] = None
    due_date: Optional[str] = None  # ISO format YYYY-MM-DD
    due_in_days: Optional[int] = None
    reminder_days_before: Optional[int] = 1
    soft_deadline: Optional[bool] = True
    confidence: Optional[float] = 1.0
    source_text: str

class UpdateItemRequest(BaseModel):
    """Request model for updating an item"""
    new_due_date: Optional[str] = None
    new_status: Optional[ItemStatus] = None
    notes: Optional[str] = None

class ItemResponse(BaseModel):
    """Response model for items"""
    id: str
    title: str
    description: Optional[str] = None
    due_date: Optional[str] = None
    created_date: str
    status: ItemStatus
    area: Optional[str] = None
    confidence: Optional[float] = None

class ListItemsResponse(BaseModel):
    """Response model for list items"""
    items: List[ItemResponse]
    total: int

class SearchResponse(BaseModel):
    """Response model for search results"""
    id: str
    title: str
    matched_field: str
    relevance: float

class ListSearchResponse(BaseModel):
    """Response model for list of search results"""
    results: List[SearchResponse]
    total: int

# ============ EVENT MODELS ============

class CreateEventRequest(BaseModel):
    """Request model for creating an event"""
    title: str
    description: Optional[str] = None
    start_time: str  # ISO format YYYY-MM-DDTHH:MM:SS
    end_time: str    # ISO format YYYY-MM-DDTHH:MM:SS
    location: Optional[str] = None
    reminder_minutes_before: Optional[int] = 15
    source_text: Optional[str] = None

class EventResponse(BaseModel):
    """Response model for events"""
    id: str
    title: str
    description: Optional[str] = None
    start_time: str
    end_time: str
    location: Optional[str] = None
    created_date: str

class ListEventsResponse(BaseModel):
    """Response model for list events"""
    events: List[EventResponse]
    total: int

# ============ NOTE MODELS ============

class SaveNoteRequest(BaseModel):
    """Request model for saving a note"""
    note_id: Optional[str] = None
    title: str
    content: str
    category: Optional[str] = None
    source_text: Optional[str] = None

class UpdateNoteRequest(BaseModel):
    """Request model for updating a note"""
    title: str
    content: str
    category: Optional[str] = None

class NoteResponse(BaseModel):
    """Response model for notes"""
    id: str
    title: str
    content: str
    category: Optional[str] = None
    created_date: str
    modified_date: str

class ListNotesResponse(BaseModel):
    """Response model for list notes"""
    notes: List[NoteResponse]
    total: int

# ============ BRIEFING MODELS ============

class BriefingItem(BaseModel):
    """Item in daily briefing"""
    id: str
    title: str
    type: str  # "task" | "event" | "reminder"
    due_date: Optional[str] = None
    status: Optional[str] = None

class DailyBriefingResponse(BaseModel):
    """Response model for daily briefing"""
    date: str
    overdue_items: List[BriefingItem]
    today_items: List[BriefingItem]
    upcoming_items: List[BriefingItem]
    summary_text: Optional[str] = None

# ============ RESPONSE WRAPPERS ============

class SuccessResponse(BaseModel):
    """Generic success response"""
    status: str = "success"
    data: Optional[dict] = None
    message: Optional[str] = None

class ErrorResponse(BaseModel):
    """Generic error response"""
    status: str = "error"
    detail: str
    code: Optional[str] = None

# Export all models
__all__ = [
    "ItemStatus",
    "CaptureItemRequest",
    "UpdateItemRequest",
    "ItemResponse",
    "ListItemsResponse",
    "SearchResponse",
    "ListSearchResponse",
    "CreateEventRequest",
    "EventResponse",
    "ListEventsResponse",
    "SaveNoteRequest",
    "UpdateNoteRequest",
    "NoteResponse",
    "ListNotesResponse",
    "BriefingItem",
    "DailyBriefingResponse",
    "SuccessResponse",
    "ErrorResponse",
]

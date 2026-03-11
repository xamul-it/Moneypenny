"""
Task/Item routers
"""
from fastapi import APIRouter, HTTPException, Query
from datetime import datetime, timedelta
from typing import Optional
from loguru import logger

from app.models import (
    CaptureItemRequest,
    UpdateItemRequest,
    ItemResponse,
    ListItemsResponse,
    ItemStatus,
)
from app.services.nextcloud import NextcloudBridge

router = APIRouter(prefix="/items", tags=["items"])
bridge = NextcloudBridge()


@router.post("/capture", status_code=201)
async def capture_item(request: CaptureItemRequest):
    """
    Capture a new item/task with natural language input.
    
    - Confidence < 0.7 goes to "inbox" for review
    - Soft deadline creates flexible reminder
    - Hard deadline creates VTODO with fixed DUE date
    """
    try:
        logger.info(f"Capturing item: {request.title} (confidence: {request.confidence})")
        
        result = bridge.create_task(
            title=request.title,
            description=request.description,
            due_date=request.due_date,
            due_in_days=request.due_in_days,
            reminder_days_before=request.reminder_days_before,
            soft_deadline=request.soft_deadline,
            confidence=request.confidence,
        )
        
        # Determine response status based on confidence
        status = "created" if request.confidence > 0.7 else "inbox"
        result["status"] = status
        
        return {
            "task_id": result["task_id"],
            "status": status,
            "title": result["title"],
            "confidence": request.confidence,
        }
    except Exception as e:
        logger.error(f"Error capturing item: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/list", response_model=ListItemsResponse)
async def list_items(
    from_date: Optional[str] = Query(None, description="From date (YYYY-MM-DD)"),
    to_date: Optional[str] = Query(None, description="To date (YYYY-MM-DD)"),
    status: Optional[ItemStatus] = Query(None, description="Filter by status"),
):
    """
    List all tasks/items with optional date range and status filters.
    
    Query params:
    - from_date: Filter items from this date (YYYY-MM-DD)
    - to_date: Filter items until this date (YYYY-MM-DD)
    - status: Filter by status (NEEDS-ACTION, IN-PROCESS, COMPLETED, CANCELLED)
    """
    try:
        logger.info(f"Listing items: from={from_date}, to={to_date}, status={status}")
        
        tasks = bridge.list_tasks(
            from_date=from_date,
            to_date=to_date,
            status=status,
        )
        
        # Convert to ItemResponse
        items = [
            ItemResponse(
                id=task["id"],
                title=task["title"],
                description=task["description"],
                due_date=task.get("due_date"),
                created_date=task["created_date"],
                status=ItemStatus(task.get("status", "NEEDS-ACTION")),
                confidence=task.get("confidence"),
            )
            for task in tasks
        ]
        
        return ListItemsResponse(items=items, total=len(items))
    except Exception as e:
        logger.error(f"Error listing items: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/update/{item_id}", status_code=200)
async def update_item(item_id: str, request: UpdateItemRequest):
    """Update task status, due date, or notes."""
    try:
        logger.info(f"Updating item: {item_id}")
        
        result = bridge.update_task(
            task_id=item_id,
            new_due_date=request.new_due_date,
            new_status=request.new_status,
            notes=request.notes,
        )
        
        return {
            "task_id": result["task_id"],
            "status": result["status"],
            "message": "Task updated successfully",
        }
    except ValueError as e:
        logger.warning(f"Item not found: {item_id}")
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error updating item: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{item_id}", status_code=200)
async def delete_item(item_id: str):
    """Delete a task/item"""
    try:
        logger.info(f"Deleting item: {item_id}")
        
        result = bridge.delete_task(item_id)
        
        return {
            "task_id": result["task_id"],
            "status": result["status"],
            "message": "Task deleted successfully",
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error deleting item: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/search", status_code=200)
async def search_items(q: str = Query(..., min_length=1, description="Search query")):
    """
    Search across all items/tasks using fuzzy matching.
    
    Query params:
    - q: Search query (required, min 1 char)
    
    Returns results ranked by relevance
    """
    try:
        logger.info(f"Searching items: {q}")
        
        results = bridge.search_items(q)
        
        return {
            "results": results,
            "total": len(results),
            "query": q,
        }
    except Exception as e:
        logger.error(f"Error searching items: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/overdue", status_code=200)
async def get_overdue_items():
    """Get all overdue tasks"""
    try:
        today = datetime.now().date().isoformat()
        tasks = bridge.list_tasks(to_date=today)
        
        return {
            "items": tasks,
            "total": len(tasks),
        }
    except Exception as e:
        logger.error(f"Error getting overdue items: {e}")
        raise HTTPException(status_code=500, detail=str(e))

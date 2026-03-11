"""
Notes routers
"""
from fastapi import APIRouter, HTTPException, Query
from typing import Optional
from loguru import logger

from app.models import (
    SaveNoteRequest,
    ListNotesResponse,
    UpdateNoteRequest,
)
from app.services.nextcloud import NextcloudBridge

router = APIRouter(prefix="/notes", tags=["notes"])
bridge = NextcloudBridge()


@router.post("/save", status_code=201)
async def save_note(request: SaveNoteRequest):
    """
    Save a new note to Nextcloud.
    
    Request body:
    - title (required): Note title
    - content (required): Note content
    - category: Optional category/folder for organizing notes
    """
    try:
        logger.info(f"Saving note: {request.title}")
        
        if request.note_id:
            result = bridge.update_note(
                note_id=request.note_id,
                title=request.title,
                content=request.content,
                category=request.category,
            )
        else:
            result = bridge.save_note(
                title=request.title,
                content=request.content,
                category=request.category,
            )
        
        return {
            "note_id": result["note_id"],
            "status": result["status"],
            "title": result["title"],
        }
    except Exception as e:
        logger.error(f"Error saving note: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/update/{note_id}", status_code=200)
async def update_note(note_id: str, request: UpdateNoteRequest):
    """Update an existing note directly on Nextcloud Notes API."""
    try:
        logger.info(f"Updating note: {note_id}")

        result = bridge.update_note(
            note_id=note_id,
            title=request.title,
            content=request.content,
            category=request.category,
        )

        return {
            "note_id": result["note_id"],
            "status": result["status"],
            "title": result["title"],
        }
    except ValueError as e:
        logger.warning(f"Note not found: {note_id}")
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error updating note: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/list")
async def list_notes(
    category: Optional[str] = Query(None, description="Optional category filter"),
):
    """
    List all notes with optional category filter.
    
    Query params:
    - category: Filter notes by category
    """
    try:
        logger.info(f"Listing notes: category={category}")
        
        notes = bridge.list_notes(category=category)
        
        return {
            "notes": notes,
            "total": len(notes),
            "category": category,
        }
    except Exception as e:
        logger.error(f"Error listing notes: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{note_id}", status_code=200)
async def delete_note(note_id: str):
    """Delete a note."""
    try:
        logger.info(f"Deleting note: {note_id}")
        result = bridge.delete_note(note_id)
        return {
            "note_id": result["note_id"],
            "status": result["status"],
            "message": "Note deleted successfully",
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error deleting note: {e}")
        raise HTTPException(status_code=500, detail=str(e))

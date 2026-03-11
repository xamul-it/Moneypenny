"""
Nextcloud bridge for CalDAV (tasks/events) and WebDAV (notes)
"""
import os
import json
import re
from datetime import datetime, timedelta
from typing import Optional, List, Dict
from pathlib import Path
from loguru import logger
import caldav
from icalendar import Event, Todo, Calendar
import requests
from requests.auth import HTTPBasicAuth
import urllib3
import uuid

# Disable SSL warnings for self-signed certificates
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

from app.models import ItemStatus

# Local storage for note metadata
NOTES_DB_FILE = Path(__file__).parent.parent.parent / ".notes_db.json"


class NextcloudBridge:
    """Handles all Nextcloud CalDAV and WebDAV operations"""
    
    def __init__(self):
        self.nextcloud_url = os.getenv("NEXTCLOUD_URL", "https://localhost")
        self.username = os.getenv("NEXTCLOUD_USER", "")
        self.app_password = os.getenv("NEXTCLOUD_PASSWORD", "")
        self.ssl_verify = os.getenv("NEXTCLOUD_SSL_VERIFY", "true").lower() == "true"
        
        # Remove trailing slash from URL
        self.nextcloud_url = self.nextcloud_url.rstrip("/")
        
        logger.info(f"Nextcloud URL: {self.nextcloud_url}")
        logger.info(f"SSL Verification: {self.ssl_verify}")
        
        # Initialize CalDAV client with SSL config
        self.caldav_url = f"{self.nextcloud_url}/remote.php/dav"
        
        try:
            self.client = caldav.DAVClient(
                url=self.caldav_url,
                username=self.username,
                password=self.app_password,
                timeout=10,
                ssl_verify_cert=self.ssl_verify,
            )
        except TypeError:
            # Older caldav version might not support ssl_verify_cert
            logger.warning("caldav version doesn't support ssl_verify_cert parameter, trying without it")
            self.client = caldav.DAVClient(
                url=self.caldav_url,
                username=self.username,
                password=self.app_password,
                timeout=10,
            )
        
        # WebDAV headers for Notes
        self.webdav_base = f"{self.nextcloud_url}/remote.php/webdav"
        self.auth = HTTPBasicAuth(self.username, self.app_password)
        
        logger.info(f"NextcloudBridge initialized: {self.nextcloud_url}")
    
    # ============ NOTE METADATA (JSON) ============
    
    def _load_notes_db(self) -> Dict:
        """Load notes metadata from local JSON file"""
        if NOTES_DB_FILE.exists():
            try:
                with open(NOTES_DB_FILE, 'r') as f:
                    return json.load(f)
            except Exception as e:
                logger.error(f"Failed to load notes DB: {e}")
                return {"notes": []}
        return {"notes": []}
    
    def _save_notes_db(self, data: Dict):
        """Save notes metadata to local JSON file"""
        try:
            with open(NOTES_DB_FILE, 'w') as f:
                json.dump(data, f, indent=2)
            logger.debug(f"Notes DB saved: {len(data.get('notes', []))} notes")
        except Exception as e:
            logger.error(f"Failed to save notes DB: {e}")
    
    def _add_note_metadata(self, note_id: str, title: str, content: str, category: Optional[str] = None):
        """Add note metadata to local DB"""
        db = self._load_notes_db()
        
        note_entry = {
            "id": note_id,
            "title": title,
            "content": content[:100],  # Store first 100 chars as preview
            "category": category or "General",
            "created_date": datetime.now().isoformat(),
            "modified_date": datetime.now().isoformat(),
        }
        
        db.get("notes", []).append(note_entry)
        self._save_notes_db(db)
        logger.debug(f"Note metadata added: {note_id}")
        
    def _get_principal(self) -> caldav.Principal:
        """Get principal object"""
        try:
            principal = self.client.principal()
            logger.debug("Principal retrieved successfully")
            return principal
        except Exception as e:
            logger.error(f"Failed to get principal: {e}")
            raise

    def _get_or_create_tasklist(self) -> caldav.Calendar:
        """Get or create default task list"""
        try:
            principal = self._get_principal()
            # Get all calendars
            calendars = principal.calendars()
            
            # Look for task list (VCALENDAR with VTODO support)
            for cal in calendars:
                if "task" in cal.name.lower() or "todo" in cal.name.lower():
                    logger.info(f"Using existing task list: {cal.name}")
                    return cal
            
            # If no task list found, create one
            logger.info("Creating new task list: Moneypenny Tasks")
            principal.make_calendar(name="Moneypenny Tasks", cal_id="moneypenny-tasks")
            calendars = principal.calendars()
            for cal in calendars:
                if "moneypenny-tasks" in cal.url:
                    return cal
                    
        except Exception as e:
            logger.error(f"Failed to get/create task list: {e}")
            raise

    def _get_or_create_calendar(self, cal_name: str = "Moneypenny Calendar") -> caldav.Calendar:
        """Get or create default calendar"""
        try:
            principal = self._get_principal()
            calendars = principal.calendars()
            
            # Look for calendar
            for cal in calendars:
                if cal_name.lower() in cal.name.lower():
                    logger.info(f"Using existing calendar: {cal.name}")
                    return cal
            
            # Create new calendar
            logger.info(f"Creating new calendar: {cal_name}")
            principal.make_calendar(name=cal_name, cal_id="moneypenny-cal")
            calendars = principal.calendars()
            for cal in calendars:
                if "moneypenny-cal" in cal.url:
                    return cal
                    
        except Exception as e:
            logger.error(f"Failed to get/create calendar: {e}")
            raise

    # ============ TASK OPERATIONS ============

    def _get_todo_component(self, todo):
        """Return VTODO component across caldav library variants."""
        if hasattr(todo, "icalendar_object"):
            return todo.icalendar_object
        if hasattr(todo, "icalendar_component"):
            return todo.icalendar_component
        if hasattr(todo, "get_icalendar_instance"):
            cal = todo.get_icalendar_instance()
            if hasattr(cal, "subcomponents"):
                for comp in cal.subcomponents:
                    if getattr(comp, "name", "") == "VTODO":
                        return comp
        if hasattr(todo, "wire_data"):
            cal = Calendar.from_ical(todo.wire_data)
            for comp in cal.subcomponents:
                if getattr(comp, "name", "") == "VTODO":
                    return comp
        raise AttributeError("Unsupported Todo object shape")

    def _get_event_component(self, event):
        """Return VEVENT component across caldav library variants."""
        if hasattr(event, "icalendar_object"):
            return event.icalendar_object
        if hasattr(event, "icalendar_component"):
            return event.icalendar_component
        if hasattr(event, "get_icalendar_instance"):
            cal = event.get_icalendar_instance()
            if hasattr(cal, "subcomponents"):
                for comp in cal.subcomponents:
                    if getattr(comp, "name", "") == "VEVENT":
                        return comp
        if hasattr(event, "wire_data"):
            cal = Calendar.from_ical(event.wire_data)
            for comp in cal.subcomponents:
                if getattr(comp, "name", "") == "VEVENT":
                    return comp
        raise AttributeError("Unsupported Event object shape")

    def _as_date_str(self, value: Optional[str]) -> Optional[str]:
        """Best-effort normalization to YYYY-MM-DD."""
        if not value:
            return None
        text = str(value)
        # Fast path for ISO date
        if re.match(r"^\d{4}-\d{2}-\d{2}$", text):
            return text
        # Extract date portion from datetime-like string
        m = re.search(r"(\d{4}-\d{2}-\d{2})", text)
        if m:
            return m.group(1)
        return None

    def _find_similar_task_id(self, title: str, due_date: Optional[str]) -> Optional[str]:
        """
        Return an existing task id if a very similar task is already present.
        This prevents duplicate tasks when clients send an "update" as a new capture.
        """
        from rapidfuzz import fuzz

        target_due = self._as_date_str(due_date)
        target_title = title.strip().lower()
        if not target_title:
            return None

        try:
            tasklist = self._get_or_create_tasklist()
            todos = tasklist.todos()
        except Exception as e:
            logger.warning(f"Could not load tasklist for deduplication: {e}")
            return None

        for todo in todos:
            task = self._parse_todo(todo)
            existing_title = str(task.get("title", "")).strip().lower()
            if not existing_title:
                continue

            title_score = fuzz.token_set_ratio(target_title, existing_title)
            existing_due = self._as_date_str(task.get("due_date"))

            same_due = target_due and existing_due and target_due == existing_due
            both_without_due = not target_due and not existing_due
            strong_title_only = title_score >= 97 and (not target_due or not existing_due)

            if title_score >= 90 and (same_due or both_without_due or strong_title_only):
                return str(task.get("id"))

        return None

    def create_task(
        self,
        title: str,
        description: Optional[str] = None,
        due_date: Optional[str] = None,
        due_in_days: Optional[int] = None,
        reminder_days_before: int = 1,
        soft_deadline: bool = True,
        confidence: float = 1.0,
    ) -> Dict:
        """Create a new task (VTODO)"""
        try:
            # Deduplicate first: if same task already exists, do not create a new object.
            normalized_due = due_date
            if not normalized_due and due_in_days:
                normalized_due = (datetime.now() + timedelta(days=due_in_days)).date().isoformat()
            existing_id = self._find_similar_task_id(title=title, due_date=normalized_due)
            if existing_id:
                logger.info(f"Task deduplicated: existing task reused {existing_id} - {title}")
                return {
                    "task_id": existing_id,
                    "status": "existing",
                    "title": title,
                }

            tasklist = self._get_or_create_tasklist()
            
            # Generate unique ID
            task_id = f"task-{uuid.uuid4().hex[:8]}"
            
            # Create VTODO
            todo = Todo()
            todo.add("uid", task_id)
            todo.add("summary", title)
            
            if description:
                todo.add("description", description)
            
            # Set due date
            due_dt = None
            if due_date:
                due_dt = datetime.fromisoformat(due_date)
            elif due_in_days:
                due_dt = datetime.now() + timedelta(days=due_in_days)
            
            if due_dt:
                todo.add("due", due_dt)
            
            # Add alarm/reminder
            if reminder_days_before and not soft_deadline:
                alarm_trigger = f"-P{reminder_days_before}D"
            else:
                alarm_trigger = "-PT24H"  # Default 24h before
            
            todo.add("dtstamp", datetime.now())
            todo.add("created", datetime.now())
            
            # Store confidence as custom field
            todo.add("x-moneypenny-confidence", str(confidence))
            todo.add("x-moneypenny-soft-deadline", str(soft_deadline))
            
            # Add to calendar
            event = tasklist.add_todo(todo)
            
            logger.info(f"Task created: {task_id} - {title}")
            return {
                "task_id": task_id,
                "status": "created if confidence > 0.7 else 'inbox'",
                "title": title,
            }
        except Exception as e:
            logger.error(f"Failed to create task: {e}")
            raise

    def list_tasks(
        self,
        from_date: Optional[str] = None,
        to_date: Optional[str] = None,
        status: Optional[ItemStatus] = None,
    ) -> List[Dict]:
        """List tasks from calendar"""
        try:
            tasklist = self._get_or_create_tasklist()
            todos = tasklist.todos()
            
            tasks = []
            for todo in todos:
                task_data = self._parse_todo(todo)
                
                # Filter by date range if specified
                if from_date or to_date:
                    due = task_data.get("due_date")
                    if from_date and due and due < from_date:
                        continue
                    if to_date and due and due > to_date:
                        continue
                
                # Filter by status if specified
                if status and task_data.get("status") != status:
                    continue
                
                tasks.append(task_data)
            
            logger.info(f"Listed {len(tasks)} tasks")
            return tasks
        except Exception as e:
            logger.error(f"Failed to list tasks: {e}")
            raise

    def update_task(
        self,
        task_id: str,
        new_due_date: Optional[str] = None,
        new_status: Optional[ItemStatus] = None,
        notes: Optional[str] = None,
    ) -> Dict:
        """Update an existing task"""
        try:
            tasklist = self._get_or_create_tasklist()
            todos = tasklist.todos()
            
            for todo in todos:
                comp = self._get_todo_component(todo)
                uid = str(comp.get("uid") or getattr(todo, "id", ""))
                if uid == task_id or str(getattr(todo, "id", "")) == task_id:
                    # Update fields
                    if new_due_date:
                        comp["due"] = datetime.fromisoformat(new_due_date)
                    if new_status:
                        comp["status"] = new_status.value
                    if notes:
                        comp["description"] = notes
                    
                    todo.save()
                    logger.info(f"Task updated: {task_id}")
                    return {"task_id": task_id, "status": "updated"}
            
            logger.warning(f"Task not found: {task_id}")
            raise ValueError(f"Task not found: {task_id}")
        except Exception as e:
            logger.error(f"Failed to update task: {e}")
            raise

    def delete_task(self, task_id: str) -> Dict:
        """Delete a task"""
        try:
            tasklist = self._get_or_create_tasklist()
            todos = tasklist.todos()
            
            for todo in todos:
                comp = self._get_todo_component(todo)
                uid = str(comp.get("uid") or getattr(todo, "id", ""))
                if uid == task_id or str(getattr(todo, "id", "")) == task_id:
                    todo.delete()
                    logger.info(f"Task deleted: {task_id}")
                    return {"task_id": task_id, "status": "deleted"}
            
            raise ValueError(f"Task not found: {task_id}")
        except Exception as e:
            logger.error(f"Failed to delete task: {e}")
            raise

    # ============ EVENT OPERATIONS ============

    def create_event(
        self,
        title: str,
        start_time: str,
        end_time: str,
        description: Optional[str] = None,
        location: Optional[str] = None,
        reminder_minutes_before: int = 15,
    ) -> Dict:
        """Create a new calendar event (VEVENT)"""
        try:
            calendar = self._get_or_create_calendar()
            
            event_id = f"event-{uuid.uuid4().hex[:8]}"
            
            event = Event()
            event.add("uid", event_id)
            event.add("summary", title)
            event.add("dtstart", datetime.fromisoformat(start_time))
            event.add("dtend", datetime.fromisoformat(end_time))
            
            if description:
                event.add("description", description)
            if location:
                event.add("location", location)
            
            event.add("dtstamp", datetime.now())
            event.add("created", datetime.now())
            
            # Add alarm
            event.add("x-moneypenny-reminder", str(reminder_minutes_before))
            
            calendar.add_event(event)
            
            logger.info(f"Event created: {event_id} - {title}")
            return {"event_id": event_id, "status": "created", "title": title}
        except Exception as e:
            logger.error(f"Failed to create event: {e}")
            raise

    def list_events(
        self,
        from_date: Optional[str] = None,
        to_date: Optional[str] = None,
    ) -> List[Dict]:
        """List calendar events"""
        try:
            calendar = self._get_or_create_calendar()
            events = calendar.events()
            
            event_list = []
            for event in events:
                event_data = self._parse_event(event)
                
                # Filter by date range if specified
                if from_date or to_date:
                    start = event_data.get("start_time")
                    if from_date and start and start < from_date:
                        continue
                    if to_date and start and start > to_date:
                        continue
                
                event_list.append(event_data)
            
            logger.info(f"Listed {len(event_list)} events")
            return event_list
        except Exception as e:
            logger.error(f"Failed to list events: {e}")
            raise

    # ============ NOTE OPERATIONS (WebDAV) ============

    # ============ NOTE OPERATIONS (Nextcloud Notes API) ============

    def _notes_api_url(self, note_id: Optional[str] = None) -> str:
        base = f"{self.nextcloud_url}/index.php/apps/notes/api/v1/notes"
        return f"{base}/{note_id}" if note_id else base

    def _normalize_note_title(self, title: str) -> str:
        # Support legacy titles like "[Category] My note"
        cleaned = re.sub(r"^\s*\[[^\]]+\]\s*", "", title or "")
        return cleaned.strip().lower()

    def _find_existing_note_id(self, title: str, category: Optional[str]) -> Optional[str]:
        """Find an existing note by normalized title/category for upsert behavior."""
        try:
            response = requests.get(
                self._notes_api_url(),
                auth=self.auth,
                verify=self.ssl_verify,
                headers={"Content-Type": "application/json"},
            )
            if response.status_code != 200:
                return None

            notes_list = response.json()
            if not isinstance(notes_list, list):
                return None

            wanted_title = self._normalize_note_title(title)
            wanted_category = (category or "").strip().lower()

            for note_data in notes_list:
                note_title = self._normalize_note_title(str(note_data.get("title", "")))
                note_category = str(note_data.get("category", "")).strip().lower()
                if note_title != wanted_title:
                    continue
                if wanted_category and note_category != wanted_category:
                    continue
                return str(note_data.get("id"))
        except Exception as e:
            logger.warning(f"Could not search existing note for upsert: {e}")
        return None

    def save_note(
        self,
        title: str,
        content: str,
        category: Optional[str] = None,
    ) -> Dict:
        """Save a note using Nextcloud Notes API (upsert by title/category)."""
        try:
            # Upsert behavior: if note already exists, update directly instead of duplicating.
            existing_id = self._find_existing_note_id(title=title, category=category)
            if existing_id:
                logger.info(f"Note deduplicated by upsert. Updating existing note {existing_id}")
                return self.update_note(
                    note_id=existing_id,
                    title=title,
                    content=content,
                    category=category,
                )

            notes_api = self._notes_api_url()
            
            # Build note content with category
            note_content = f"{content}"
            if category:
                note_content = f"**Category:** {category}\n\n{content}"
            
            # Keep title clean; category is already represented by Notes API category field.
            full_title = title
            
            payload = {
                "title": full_title,
                "content": note_content,
                "category": category or "",
            }
            
            logger.info(f"Saving note via Notes API: {full_title}")
            
            response = requests.post(
                notes_api,
                json=payload,
                auth=self.auth,
                verify=self.ssl_verify,
                headers={"Content-Type": "application/json"},
            )
            
            logger.info(f"Notes API response status: {response.status_code}")
            logger.debug(f"Response: {response.text[:200]}")
            
            if response.status_code in [200, 201]:
                try:
                    data = response.json()
                    # Response is directly the note object (not wrapped in OCS)
                    note_id = str(data.get("id", "unknown"))
                    logger.info(f"Note created via Notes API: {note_id} - {full_title}")
                    
                    return {
                        "note_id": note_id,
                        "status": "created",
                        "title": title,
                        "category": category,
                    }
                except Exception as e:
                    logger.warning(f"Could not parse response: {e}")
                    note_id = f"note-{uuid.uuid4().hex[:8]}"
                    return {
                        "note_id": note_id,
                        "status": "created",
                        "title": title,
                        "category": category,
                    }
            else:
                error_msg = f"Failed to save note: HTTP {response.status_code}"
                logger.error(error_msg)
                raise Exception(error_msg)
        except Exception as e:
            logger.error(f"Failed to save note: {e}")
            raise

    def update_note(
        self,
        note_id: str,
        title: str,
        content: str,
        category: Optional[str] = None,
    ) -> Dict:
        """Update an existing note using Nextcloud Notes API."""
        try:
            payload = {
                "title": title,
                "content": content,
                "category": category or "",
            }
            response = requests.put(
                self._notes_api_url(note_id),
                json=payload,
                auth=self.auth,
                verify=self.ssl_verify,
                headers={"Content-Type": "application/json"},
            )

            if response.status_code in [200, 204]:
                logger.info(f"Note updated: {note_id} - {title}")
                return {
                    "note_id": str(note_id),
                    "status": "updated",
                    "title": title,
                    "category": category,
                }
            if response.status_code == 404:
                raise ValueError(f"Note not found: {note_id}")

            raise Exception(f"Failed to update note: HTTP {response.status_code}")
        except Exception as e:
            logger.error(f"Failed to update note: {e}")
            raise

    def delete_note(self, note_id: str) -> Dict:
        """Delete a note using Nextcloud Notes API."""
        try:
            response = requests.delete(
                self._notes_api_url(note_id),
                auth=self.auth,
                verify=self.ssl_verify,
                headers={"Content-Type": "application/json"},
            )
            if response.status_code in [200, 204]:
                return {"note_id": str(note_id), "status": "deleted"}
            if response.status_code == 404:
                raise ValueError(f"Note not found: {note_id}")
            raise Exception(f"Failed to delete note: HTTP {response.status_code}")
        except Exception as e:
            logger.error(f"Failed to delete note: {e}")
            raise

    def list_notes(self, category: Optional[str] = None) -> List[Dict]:
        """List notes using Nextcloud Notes API"""
        try:
            notes_api = self._notes_api_url()
            
            logger.info(f"Listing notes from Notes API: category={category}")
            
            response = requests.get(
                notes_api,
                auth=self.auth,
                verify=self.ssl_verify,
                headers={"Content-Type": "application/json"},
            )
            
            logger.info(f"Notes API list response status: {response.status_code}")
            
            if response.status_code == 200:
                try:
                    data = response.json()
                    # Response is directly a list of notes
                    notes_list = data if isinstance(data, list) else []
                    
                    # Parse notes
                    notes = []
                    for note_data in notes_list:
                        note_category = note_data.get("category", "General")
                        note_title = note_data.get("title", "Untitled")
                        
                        # Filter by category if specified
                        if category:
                            if category.lower() not in note_category.lower() and category.lower() not in note_title.lower():
                                continue
                        
                        note = {
                            "id": str(note_data.get("id", "unknown")),
                            "title": note_title,
                            "content": note_data.get("content", "")[:100],  # Preview
                            "category": note_category,
                            "created_date": datetime.fromtimestamp(note_data.get("modified", 0)).isoformat() if note_data.get("modified") else datetime.now().isoformat(),
                            "modified_date": datetime.fromtimestamp(note_data.get("modified", 0)).isoformat() if note_data.get("modified") else datetime.now().isoformat(),
                        }
                        notes.append(note)
                    
                    logger.info(f"Found {len(notes)} notes")
                    return notes
                except Exception as e:
                    logger.error(f"Failed to parse Notes API response: {e}")
                    return []
            else:
                logger.error(f"Notes API error: {response.status_code}")
                return []
        except Exception as e:
            logger.error(f"Failed to list notes: {e}")
            return []

    # ============ HELPER METHODS ============

    def _parse_todo(self, todo) -> Dict:
        """Parse a VTODO object"""
        try:
            ical = self._get_todo_component(todo)
        except Exception:
            logger.warning(f"Could not parse TODO object: {todo}")
            return {"id": "unknown", "title": "Unknown", "description": None, "due_date": None, "status": "NEEDS-ACTION", "created_date": "", "confidence": 1.0}
        
        return {
            "id": str(ical.get("uid", getattr(todo, "id", "unknown"))),
            "title": str(ical.get("summary", "Untitled")),
            "description": ical.get("description"),
            "due_date": str(ical.get("due", "")) if ical.get("due") else None,
            "status": ical.get("status", "NEEDS-ACTION"),
            "created_date": str(ical.get("created", "")),
            "confidence": float(ical.get("x-moneypenny-confidence", 1.0)),
        }

    def _parse_event(self, event) -> Dict:
        """Parse a VEVENT object"""
        try:
            ical = self._get_event_component(event)
        except Exception:
            logger.warning(f"Could not parse EVENT object: {event}")
            return {"id": "unknown", "title": "Unknown", "description": None, "start_time": "", "end_time": "", "location": None, "created_date": ""}
        
        return {
            "id": str(ical.get("uid", getattr(event, "id", "unknown"))),
            "title": str(ical.get("summary", "Untitled")),
            "description": ical.get("description"),
            "start_time": str(ical.get("dtstart", "")),
            "end_time": str(ical.get("dtend", "")),
            "location": ical.get("location"),
            "created_date": str(ical.get("created", "")),
        }

    def search_items(self, query: str) -> List[Dict]:
        """Search across tasks and events"""
        try:
            tasks = self.list_tasks()
            events = self.list_events()
            
            results = []
            
            # Search tasks
            for task in tasks:
                relevance = self._calculate_relevance(query, task)
                if relevance > 0.3:
                    results.append({
                        "id": task["id"],
                        "title": task["title"],
                        "type": "task",
                        "matched_field": "title" if query.lower() in task["title"].lower() else "description",
                        "relevance": relevance,
                    })
            
            # Search events
            for event in events:
                relevance = self._calculate_relevance(query, event)
                if relevance > 0.3:
                    results.append({
                        "id": event["id"],
                        "title": event["title"],
                        "type": "event",
                        "matched_field": "title" if query.lower() in event["title"].lower() else "description",
                        "relevance": relevance,
                    })
            
            logger.info(f"Search found {len(results)} results for: {query}")
            return sorted(results, key=lambda x: x["relevance"], reverse=True)
        except Exception as e:
            logger.error(f"Search failed: {e}")
            raise

    def _calculate_relevance(self, query: str, item: Dict) -> float:
        """Calculate relevance score for search"""
        from rapidfuzz import fuzz
        
        try:
            title_score = fuzz.token_set_ratio(query.lower(), str(item.get("title", "")).lower()) / 100
            description = item.get("description", "")
            # Ensure description is a string
            description = str(description) if description else ""
            desc_score = fuzz.token_set_ratio(query.lower(), description.lower()) / 100 if description else 0
            
            return max(title_score * 0.7, desc_score * 0.3)
        except Exception as e:
            logger.warning(f"Error calculating relevance: {e}")
            return 0.0

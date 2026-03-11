# API Documentation - Moneypenny Backend

## Overview
Moneypenny Backend è un service FastAPI che interfaccia GPT con Nextcloud (CalDAV, WebDAV) per gestire task, eventi e note attraverso linguaggio naturale.

## Quick Start

### Prerequisites
- Nextcloud AIO instance running locally (o remoto)
- Python 3.12+
- Virtual environment (.venv)

### Installation

```bash
# Activate virtual environment
source .venv/bin/activate

# Install requirements
pip install -r requirements.txt
```

### Configuration

Modifica `.env` con i tuoi parametri Nextcloud:

```env
NEXTCLOUD_URL=https://localhost          # URL della tua istanza Nextcloud
NEXTCLOUD_USER=admin                     # Username
NEXTCLOUD_PASSWORD=changeme              # App password (NON password admin)
NEXTCLOUD_SSL_VERIFY=false               # true/false per self-signed certs
HOST=0.0.0.0
PORT=8000
ENV=development
LOG_LEVEL=INFO
CORS_ORIGINS=http://localhost:3000,http://localhost:8000,http://localhost:8080
```

### Running

```bash
# Option 1: Direct uvicorn
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Option 2: Using run script
bash run.sh

# Option 3: Background (with nohup)
nohup python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 > moneypenny.log 2>&1 &
```

API Documentation will be available at:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **OpenAPI JSON**: http://localhost:8000/openapi.json

---

## API Endpoints

### System Health

#### GET /health
Health check endpoint.

**Response** (200 OK):
```json
{
  "status": "healthy",
  "service": "Moneypenny Backend",
  "version": "0.1.0"
}
```

#### GET /status
System status and configuration.

**Response** (200 OK):
```json
{
  "status": "running",
  "nextcloud_configured": true,
  "nextcloud_url": "localhost",
  "environment": "development"
}
```

---

## Items/Tasks API

### POST /api/v1/items/capture
Capture a new task from natural language.

**Request Body**:
```json
{
  "title": "Controllare contratto affitto",
  "description": "Controllare il contratto dell'affitto di Borgo Panigale",
  "due_date": null,
  "due_in_days": 14,
  "reminder_days_before": 1,
  "soft_deadline": true,
  "confidence": 0.92,
  "source_text": "Ricordami tra 14 giorni di controllare il contratto affitto"
}
```

**Response** (201 Created):
```json
{
  "task_id": "task-abc12345",
  "status": "created",
  "title": "Controllare contratto affitto",
  "confidence": 0.92
}
```

**Notes**:
- `confidence < 0.7` → item goes to "inbox" for review
- `soft_deadline: true` → flexible reminder instead of hard deadline
- `due_date` and `due_in_days` are mutually exclusive (use one or the other)

---

### GET /api/v1/items/list
List all tasks with optional filters.

**Query Parameters**:
- `from_date` (optional): YYYY-MM-DD format
- `to_date` (optional): YYYY-MM-DD format
- `status` (optional): NEEDS-ACTION, IN-PROCESS, COMPLETED, CANCELLED

**Example**:
```
GET /api/v1/items/list?from_date=2026-03-01&to_date=2026-03-31&status=NEEDS-ACTION
```

**Response** (200 OK):
```json
{
  "items": [
    {
      "id": "task-abc12345",
      "title": "Controllare contratto affitto",
      "description": "Controllare il contratto dell'affitto di Borgo Panigale",
      "due_date": "2026-03-24",
      "created_date": "2026-03-10T10:04:00",
      "status": "NEEDS-ACTION",
      "area": null,
      "confidence": 0.92
    }
  ],
  "total": 1
}
```

---

### PUT /api/v1/items/update/{item_id}
Update an existing task.

**Path Parameter**:
- `item_id`: Task ID (e.g., "task-abc12345")

**Request Body**:
```json
{
  "new_due_date": "2026-03-25",
  "new_status": "IN-PROCESS",
  "notes": "Spostato di un giorno su richiesta"
}
```

**Response** (200 OK):
```json
{
  "task_id": "task-abc12345",
  "status": "updated",
  "message": "Task updated successfully"
}
```

---

### DELETE /api/v1/items/{item_id}
Delete a task.

**Response** (200 OK):
```json
{
  "task_id": "task-abc12345",
  "status": "deleted",
  "message": "Task deleted successfully"
}
```

---

### GET /api/v1/items/search
Search tasks by keyword (fuzzy matching).

**Query Parameters**:
- `q` (required): Search query (min 1 character)

**Example**:
```
GET /api/v1/items/search?q=contratto
```

**Response** (200 OK):
```json
{
  "results": [
    {
      "id": "task-abc12345",
      "title": "Controllare contratto affitto",
      "type": "task",
      "matched_field": "title",
      "relevance": 0.95
    }
  ],
  "total": 1,
  "query": "contratto"
}
```

---

### GET /api/v1/items/overdue
Get all overdue tasks.

**Response** (200 OK):
```json
{
  "items": [
    {
      "id": "task-old123",
      "title": "Attività scaduta",
      "due_date": "2026-02-28",
      "status": "NEEDS-ACTION",
      "created_date": "2026-02-15T09:00:00"
    }
  ],
  "total": 1
}
```

---

## Events API

### POST /api/v1/events/create
Create a new calendar event.

**Request Body**:
```json
{
  "title": "Riunione con cliente",
  "description": "Riunione mensile con il cliente ABC",
  "start_time": "2026-03-15T14:00:00",
  "end_time": "2026-03-15T15:00:00",
  "location": "Office - Meeting Room 1",
  "reminder_minutes_before": 15
}
```

**Response** (201 Created):
```json
{
  "event_id": "event-xyz98765",
  "status": "created",
  "title": "Riunione con cliente"
}
```

---

### GET /api/v1/events/list
List all calendar events with optional date filter.

**Query Parameters**:
- `from_date` (optional): YYYY-MM-DD format
- `to_date` (optional): YYYY-MM-DD format

**Response** (200 OK):
```json
{
  "events": [
    {
      "id": "event-xyz98765",
      "title": "Riunione con cliente",
      "description": "Riunione mensile con il cliente ABC",
      "start_time": "2026-03-15T14:00:00",
      "end_time": "2026-03-15T15:00:00",
      "location": "Office - Meeting Room 1",
      "created_date": "2026-03-10T10:04:00"
    }
  ],
  "total": 1
}
```

---

### GET /api/v1/events/today
Get all events for today.

**Response** (200 OK):
```json
{
  "events": [...],
  "total": 0
}
```

---

## Notes API

### POST /api/v1/notes/save
Save a new note to Nextcloud.

**Request Body**:
```json
{
  "title": "Appunti riunione Q1",
  "content": "- Revisione budget\n- Piano marketing\n- Staffing",
  "category": "Meetings"
}
```

**Response** (201 Created):
```json
{
  "note_id": "note-note12345",
  "status": "saved",
  "title": "Appunti riunione Q1"
}
```

---

### GET /api/v1/notes/list
List all saved notes.

**Query Parameters**:
- `category` (optional): Filter by category

**Response** (200 OK):
```json
{
  "notes": [...],
  "total": 2,
  "category": null
}
```

---

## Briefing API

### GET /api/v1/briefing/daily
Generate daily briefing for a specific date.

**Query Parameters**:
- `date` (optional): YYYY-MM-DD format (defaults to today)

**Response** (200 OK):
```json
{
  "date": "2026-03-10",
  "overdue_items": [
    {
      "id": "task-old1",
      "title": "Task scaduto",
      "type": "task",
      "due_date": "2026-02-28",
      "status": "NEEDS-ACTION"
    }
  ],
  "today_items": [
    {
      "id": "task-today1",
      "title": "Task di oggi",
      "type": "task",
      "due_date": "2026-03-10",
      "status": "NEEDS-ACTION"
    }
  ],
  "upcoming_items": [
    {
      "id": "task-future1",
      "title": "Task futuro",
      "type": "task",
      "due_date": "2026-03-15",
      "status": null
    }
  ],
  "summary_text": "🔴 **Overdue (1 items):**\n  - Task scaduto\n\n📅 **Today (1 items):**\n  - Task di oggi\n\n🔵 **Upcoming (1 items):**\n  - Task futuro"
}
```

---

### GET /api/v1/briefing/upcoming
Get briefing for upcoming days.

**Query Parameters**:
- `days` (optional): Number of days ahead (1-30, default 7)

**Response** (200 OK):
```json
{
  "date": "2026-03-10",
  "overdue_items": [],
  "today_items": [],
  "upcoming_items": [
    {
      "id": "task1",
      "title": "Task della prossima settimana",
      "type": "task",
      "due_date": "2026-03-17",
      "status": null
    }
  ],
  "summary_text": "🔵 **Upcoming (1 items):**\n  - Task della prossima settimana"
}
```

---

## Error Handling

All errors return a JSON response with appropriate HTTP status code:

```json
{
  "detail": "Item not found"
}
```

Common HTTP Status Codes:
- `200 OK` - Successful GET/PUT request
- `201 Created` - Successful POST request
- `400 Bad Request` - Invalid input
- `404 Not Found` - Resource not found
- `500 Internal Server Error` - Server error

---

## Integration with Custom GPT

The Custom GPT should call these endpoints via Actions. Example JSON payloads for GPT:

### Capture Task Action
```json
{
  "tool": "create_task",
  "arguments": {
    "title": "Controllare fatture marzo",
    "description": "Verificare e archiviare le fatture del mese",
    "due_in_days": 7,
    "soft_deadline": true,
    "confidence": 0.85,
    "source_text": "Ricordami tra una settimana di controllare le fatture di marzo"
  }
}
```

### List Tasks Action
```json
{
  "tool": "list_tasks",
  "arguments": {
    "from_date": "2026-03-01",
    "to_date": "2026-03-31",
    "status": "NEEDS-ACTION"
  }
}
```

### Daily Briefing Action
```json
{
  "tool": "get_daily_briefing",
  "arguments": {}
}
```

---

## Troubleshooting

### Nextcloud Connection Issues
1. Verify `.env` configuration:
   - `NEXTCLOUD_URL` is reachable
   - `NEXTCLOUD_USER` is correct
   - `NEXTCLOUD_PASSWORD` is an **app password** (not admin password)
   - `NEXTCLOUD_SSL_VERIFY` is set to `false` for self-signed certificates

2. Check logs:
   ```bash
   tail -f moneypenny.log
   ```

### CalDAV Issues
- Ensure Nextcloud has CalDAV enabled
- Check if calendars/tasklists exist in Nextcloud UI
- Verify user has read/write permissions

### WebDAV Notes Issues
- Ensure WebDAV is enabled in Nextcloud
- Check file permissions for uploads
- Verify `Moneypenny-Notes` directory exists or can be created

---

## Performance & Limits

- Search results limited to top 50 matches
- Briefing upcoming items capped at 5 in summary display
- API timeout: 10 seconds per request
- Max request size: 1MB

---

## Security Considerations

1. **Always use app passwords**, never admin credentials
2. **Enable HTTPS** in production (self-signed acceptable for local)
3. **Restrict CORS origins** to trusted domains
4. **Log sensitive operations** (audit trail)
5. **Validate input** from GPT actions
6. **Use environment variables** for secrets, never commit to git

---

## Development

### Run in Development Mode
```bash
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### Run Tests
```bash
# TODO: Add pytest tests
pytest tests/
```

### Code Structure
```
app/
├── main.py              # FastAPI app entry point
├── models.py            # Pydantic models
├── services/
│   └── nextcloud.py    # Nextcloud CalDAV/WebDAV bridge
└── routers/
    ├── items.py        # Task endpoints
    ├── events.py       # Event endpoints
    ├── notes.py        # Note endpoints
    └── briefing.py     # Briefing endpoints
```

---

## License & Credits

Moneypenny Backend - Part of the Moneypenny AI Secretary project.

# Moneypenny - Quick Start Guide

## 📋 Overview

Moneypenny è un sistema di **AI Secretary** fatta con GPT che interfaccia con Nextcloud AIO per gestire task, eventi e note tramite linguaggio naturale.

**Architettura:**
- 🎯 **Frontend**: Custom GPT con Actions
- ⚙️ **Backend**: FastAPI (questo progetto)
- 📅 **Storage**: Nextcloud AIO (CalDAV/WebDAV)

---

## 🚀 Quick Start (5 minuti)

### 1. Prerequisites

```bash
# Verify Python 3.12+
python3 --version

# Verify virtual environment is set up
ls -la .venv/
```

### 2. Configure Nextcloud

Edit `.env`:

```env
NEXTCLOUD_URL=https://localhost      # Your Nextcloud URL
NEXTCLOUD_USER=admin                 # Your username
NEXTCLOUD_PASSWORD=<app_password>    # NOT admin password!
NEXTCLOUD_SSL_VERIFY=false           # For self-signed certs
```

**⚠️ IMPORTANT**: Use an **app password** from Nextcloud > Settings > Security, NOT your admin password!

### 3. Install Dependencies

```bash
source .venv/bin/activate
pip install -r requirements.txt
```

### 4. Start Backend

```bash
# Option A: Direct start
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Option B: Use provided script
bash run.sh

# Option C: Background with nohup
nohup python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 > moneypenny.log 2>&1 &
```

### 5. Verify It's Running

```bash
# Check health
curl http://localhost:8000/health

# Open API docs
open http://localhost:8000/docs
# or
xdg-open http://localhost:8000/docs

# Check status
curl http://localhost:8000/status
```

### 6. Test Endpoints (Optional)

```bash
source .venv/bin/activate
python test_api.py
```

---

## 📡 API Endpoints

### Basic Flow

```
┌─────────────────┐
│   Custom GPT    │
│   (Frontend)    │
└────────┬────────┘
         │ HTTP/JSON
         ▼
┌─────────────────────────────────┐
│    FastAPI Backend (8000)       │
├─────────────────────────────────┤
│ POST   /api/v1/items/capture    │
│ GET    /api/v1/items/list       │
│ PUT    /api/v1/items/update/:id │
│ GET    /api/v1/items/search     │
│                                 │
│ POST   /api/v1/events/create    │
│ GET    /api/v1/events/list      │
│                                 │
│ POST   /api/v1/notes/save       │
│ GET    /api/v1/notes/list       │
│                                 │
│ GET    /api/v1/briefing/daily   │
│ GET    /api/v1/briefing/upcoming│
└────────┬────────────────────────┘
         │ CalDAV + WebDAV
         ▼
┌─────────────────┐
│  Nextcloud AIO  │
│  (Storage)      │
└─────────────────┘
```

### Example Calls

**Capture a Task:**
```bash
curl -X POST http://localhost:8000/api/v1/items/capture \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Review budget Q1",
    "description": "Check and approve Q1 budget",
    "due_in_days": 7,
    "soft_deadline": true,
    "confidence": 0.9,
    "source_text": "Ricordami tra una settimana di rivedere il budget"
  }'
```

**List Tasks:**
```bash
curl http://localhost:8000/api/v1/items/list
```

**Create Event:**
```bash
curl -X POST http://localhost:8000/api/v1/events/create \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Team Meeting",
    "start_time": "2026-03-15T14:00:00",
    "end_time": "2026-03-15T15:00:00",
    "location": "Conference Room A"
  }'
```

**Daily Briefing:**
```bash
curl http://localhost:8000/api/v1/briefing/daily
```

---

## 📚 Complete Documentation

For detailed API documentation, see [API_DOCUMENTATION.md](API_DOCUMENTATION.md).

---

## 🔧 Troubleshooting

### Connection Error to Nextcloud

```bash
# Check .env
cat .env

# Verify Nextcloud is running
curl -k https://localhost/

# Check app password was set correctly (NOT admin password)
# Go to Nextcloud > Settings > Security > Create app password
```

### Import Errors

```bash
# Reinstall dependencies
source .venv/bin/activate
pip install -r requirements.txt --force-reinstall

# Restart server
```

### Check Logs

```bash
# View live logs (if running with --reload)
tail -f moneypenny.log

# Or check terminal output
```

### CalDAV Issues

Verify in Nextcloud UI:
1. Calendars section exists
2. You can create a calendar called "Moneypenny Calendar"
3. You can create a task list called "Moneypenny Tasks"

---

## 🧪 Development Mode

```bash
# Install with development dependencies
source .venv/bin/activate
pip install -r requirements.txt

# Run with auto-reload
python -m uvicorn app.main:app --reload

# View logs
tail -f moneypenny.log
```

---

## 📦 Project Structure

```
Moneypenny/
├── app/
│   ├── main.py              # FastAPI app entry
│   ├── models.py            # Pydantic data models
│   ├── services/
│   │   └── nextcloud.py    # Nextcloud bridge
│   └── routers/
│       ├── items.py         # Task endpoints
│       ├── events.py        # Event endpoints
│       ├── notes.py         # Note endpoints
│       └── briefing.py      # Briefing endpoints
├── .env                     # Configuration (add yours)
├── .venv/                   # Virtual environment
├── requirements.txt         # Dependencies
├── run.sh                   # Start script
├── test_api.py             # API test suite
├── README.md               # Project overview
├── API_DOCUMENTATION.md    # Complete API docs
└── QUICKSTART.md           # This file
```

---

## 🔐 Security Notes

✅ **DO:**
- Use app passwords (not admin credentials)
- Enable HTTPS in production
- Run on localhost for development
- Keep `.env` out of git (add `.env` to `.gitignore`)
- Log all operations for audit trail

❌ **DON'T:**
- Commit `.env` to git
- Use admin credentials
- Disable SSL in production
- Expose port 8000 to the internet without authentication

---

## 📞 Next Steps

1. ✅ Backend is running - you're here!
2. ⏭️ Configure Custom GPT with Actions pointing to `/docs` 
3. ⏭️ Test natural language commands
4. ⏭️ Deploy to production with proper security

---

## 🤝 Support

- See [API_DOCUMENTATION.md](API_DOCUMENTATION.md) for detailed endpoint reference
- Check logs: `tail -f moneypenny.log`
- Test endpoints: `python test_api.py`
- View interactive docs: http://localhost:8000/docs

Happy organizing! 🎯

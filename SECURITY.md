# 🔐 Moneypenny Security & CustomGPT Setup

## API Key Authentication

The Moneypenny backend is now protected with **API Key authentication**. Only authenticated requests can access the `/api/v1/*` endpoints.

### Current Configuration

- **Status**: ✅ Active
- **API Key**: `moneypenny-sk-7a9f3b2c4d8e1f5g6h9k0m2n3p5q7r9t`
- **Protected Endpoints**: All `/api/v1/*` routes
- **Public Endpoints**: `/health`, `/docs`, `/status`, `/` (no authentication required)

## How to Access Protected Endpoints

### Method 1: X-API-Key Header (Recommended)

```bash
curl -X GET http://localhost:8000/api/v1/notes/list \
  -H "X-API-Key: moneypenny-sk-7a9f3b2c4d8e1f5g6h9k0m2n3p5q7r9t"
```

### Method 2: Authorization Bearer Token

```bash
curl -X GET http://localhost:8000/api/v1/notes/list \
  -H "Authorization: Bearer moneypenny-sk-7a9f3b2c4d8e1f5g6h9k0m2n3p5q7r9t"
```

## Setting Up OpenAI CustomGPT

### Step 1: Create or Edit Your Custom GPT
1. Go to https://chatgpt.com/gpts/editor
2. Create a new GPT or edit existing "Moneypenny"
3. Navigate to the "**Configure**" tab at the top

### Step 2: Add API Actions

In the **"Actions"** section:

1. Click **"Create new action"**
2. **Schema URL**: Set to your backend URL with `/openapi.json`
   - Example: `https://your-domain.com/openapi.json`
3. **Authentication type**: Select **"API Key"**
4. **Auth type**: **"Custom"**
5. **Custom Header Name**: `X-API-Key`
6. **Custom Header Value**: `moneypenny-sk-7a9f3b2c4d8e1f5g6h9k0m2n3p5q7r9t`

### Step 3: Save and Test

1. Click **"Save"** on the action
2. Test by asking your GPT questions like:
   - "Save a note about the meeting"
   - "What tasks do I have today?"
   - "Show me today's calendar"

## API Endpoints (All Protected)

All endpoints require the API Key:

### Items (Tasks)
- `POST /api/v1/items/capture` - Create a task
- `GET /api/v1/items/list` - List all tasks
- `PUT /api/v1/items/update/{id}` - Update a task
- `DELETE /api/v1/items/{id}` - Delete a task
- `GET /api/v1/items/overdue` - Get overdue tasks
- `GET /api/v1/items/search` - Search tasks

### Events (Calendar)
- `POST /api/v1/events/create` - Create event
- `GET /api/v1/events/list` - List events
- `GET /api/v1/events/today` - Today's events

### Notes
- `POST /api/v1/notes/save` - Create note
- `GET /api/v1/notes/list` - List notes

### Briefing
- `GET /api/v1/briefing/daily` - Daily briefing
- `GET /api/v1/briefing/upcoming` - Upcoming tasks

## Security Best Practices

### For Development
- Keep `SECURITY_ENABLED=true` (current setting)
- Use the provided API key for testing
- Use `NEXTCLOUD_SSL_VERIFY=false` only in dev with self-signed certs

### For Production
1. **Rotate the API Key**:
   ```bash
   python -c "import secrets; print(secrets.token_urlsafe(32))"
   ```
   Update in `.env` file: `MONEYPENNY_API_KEY=<new-key>`

2. **Set NEXTCLOUD_SSL_VERIFY=true** for HTTPS with valid certificates

3. **Restrict CORS Origins** in `.env`:
   ```
   CORS_ORIGINS=https://your-domain.com
   ```

4. **Use HTTPS everywhere** (OpenAI requires it for Custom GPT)

5. **Keep `.env` file secure** - Never commit to version control

6. **Monitor logs** for unauthorized access attempts:
   - Logs show `🔒 DENIED` for failed auth attempts
   - Logs show `✅ AUTHORIZED` for successful requests

## Disabling Security (Development Only)

If you need to test without authentication:

```env
SECURITY_ENABLED=false
```

⚠️ **WARNING**: Only use in development on localhost. Never disable security in production!

## Error Responses

### 401 Unauthorized (Missing API Key)
```json
{
  "detail": "Missing API Key. Provide X-API-Key or Authorization: Bearer <key>"
}
```

### 403 Forbidden (Invalid API Key)
```json
{
  "detail": "Invalid API Key"
}
```

## Testing Authentication

Run the included test suite:

```bash
python test_auth.py
```

Expected output shows all tests passing with correct authentication behavior.

## Troubleshooting

### CustomGPT Can't Access API

1. **Check API Key**: Verify the key in `.env` matches CustomGPT configuration
2. **Check URL**: Ensure backend is running and accessible from OpenAI servers
3. **Check CORS**: Verify CORS is enabled (it is by default)
4. **Test endpoint**: Call `/health` to verify backend is up

### "Invalid API Key" Error

1. Copy the exact key from `.env`
2. Paste it in CustomGPT configuration
3. Restart CustomGPT conversation
4. Check logs for `🔒 DENIED` messages

## Support

- Backend logs show all authentication events
- Use `jq` to format JSON responses: `curl ... | jq`
- Check `/docs` for full OpenAPI documentation (public, no auth needed)

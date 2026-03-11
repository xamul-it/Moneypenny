#!/bin/bash
# Start Moneypenny Backend on port 7999
# Usage: ./run-backend.sh

cd /home/htpc/Progetti/Moneypenny

echo "🚀 Starting Moneypenny Backend..."
echo "   Port: 7999 (internal)"
echo "   Exposed: https://ilz.duckdns.org:8000 (via Apache reverse proxy)"
echo ""

# Activate venv
source .venv/bin/activate

# Run backend
python -m uvicorn app.main:app \
    --host 0.0.0.0 \
    --port 7999 \
    --log-level info

# If you want to run in background, use:
# nohup python -m uvicorn app.main:app --host 0.0.0.0 --port 7999 > backend.log 2>&1 &
# echo "Backend started (PID: $!)"

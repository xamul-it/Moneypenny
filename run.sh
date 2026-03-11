#!/usr/bin/env bash

# Moneypenny Backend - Start Script

set -e

echo "🚀 Moneypenny Backend - Starting..."

# Load environment variables
if [ -f .env ]; then
    echo "📝 Loading .env"
    #export $(cat .env | xargs)
    source .env
fi

# Activate virtual environment if exists
if [ -d .venv ]; then
    echo "🔌 Activating virtual environment..."
    source .venv/bin/activate
fi

# Start FastAPI server
echo "▶️  Starting FastAPI server on ${HOST}:${PORT}..."
echo "📚 API Docs available at: http://localhost:${PORT}/docs"
echo ""

python -m uvicorn app.main:app \
    --host "${HOST}" \
    --port "${PORT}" \
    --reload

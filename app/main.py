"""
Moneypenny Backend - FastAPI Application
AI Secretary powered by GPT and Nextcloud
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
env_file = Path(__file__).parent.parent / ".env"
if env_file.exists():
    load_dotenv(env_file)

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger
import sys

# Configure logging
logger.remove()  # Remove default handler
logger.add(
    sys.stderr,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan> - <level>{message}</level>",
    level=os.getenv("LOG_LEVEL", "INFO"),
)

# Import routers
from app.routers import items, events, notes, briefing

# Import security middleware
from app.middleware import APIKeyMiddleware, get_security_config

# Create FastAPI app with servers for OpenAI CustomGPT
app = FastAPI(
    title="Moneypenny Backend",
    description="AI Secretary backend with Nextcloud integration (CalDAV, WebDAV)",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    servers=[
        {
            "url": "https://moneypenny-ilz.duckdns.org",
            "description": "Production - Moneypenny Backend",
        },
    ],
)

# Add CORS middleware
allowed_origins = os.getenv("CORS_ORIGINS", "http://localhost:3000,http://localhost:8000").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

logger.info("CORS configured for origins: {}", allowed_origins)

# Add API Key Authentication middleware for CustomGPT
security_config = get_security_config()
if security_config["api_key"]:
    app.add_middleware(
        APIKeyMiddleware,
        api_key=security_config["api_key"],
        enabled=security_config["enabled"],
    )
    status = "✅ ENABLED" if security_config["enabled"] else "⚠️ DISABLED"
    logger.info(f"API Key Authentication {status} - ID: moneypenny-sk-*")
else:
    logger.warning("⚠️ API Key Authentication NOT configured")



# Health check endpoint
@app.get("/health", tags=["system"])
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "Moneypenny Backend",
        "version": "0.1.0",
    }


# Status endpoint
@app.get("/status", tags=["system"])
async def get_status():
    """Get system status"""
    nextcloud_url = os.getenv("NEXTCLOUD_URL", "not_set")
    return {
        "status": "running",
        "nextcloud_configured": bool(nextcloud_url != "not_set"),
        "nextcloud_url": nextcloud_url.split("://")[-1] if "://" in nextcloud_url else nextcloud_url,
        "environment": os.getenv("ENV", "development"),
    }


# Include routers
app.include_router(items.router, prefix="/api/v1")
app.include_router(events.router, prefix="/api/v1")
app.include_router(notes.router, prefix="/api/v1")
app.include_router(briefing.router, prefix="/api/v1")

logger.info("Routers registered:")
logger.info("  - /api/v1/items (tasks/capture)")
logger.info("  - /api/v1/events (calendar)")
logger.info("  - /api/v1/notes (notes)")
logger.info("  - /api/v1/briefing (daily briefing)")


# Root endpoint
@app.get("/", tags=["system"])
async def root():
    """Root endpoint with API documentation links"""
    return {
        "message": "Moneypenny Backend - AI Secretary on Nextcloud",
        "docs": "/docs",
        "redoc": "/redoc",
        "openapi": "/openapi.json",
        "health": "/health",
        "status": "/status",
        "api_version": "v1",
        "endpoints": {
            "items": "/api/v1/items",
            "events": "/api/v1/events",
            "notes": "/api/v1/notes",
            "briefing": "/api/v1/briefing",
        },
    }


# Exception handlers
@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """Handle general exceptions"""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return {
        "status": "error",
        "detail": "Internal server error",
        "type": type(exc).__name__,
    }


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    host = os.getenv("HOST", "0.0.0.0")
    
    logger.info(f"Starting Moneypenny Backend on {host}:{port}")
    
    uvicorn.run(
        "app.main:app",
        host=host,
        port=port,
        reload=os.getenv("ENV", "development") == "development",
        log_level=os.getenv("LOG_LEVEL", "info").lower(),
    )

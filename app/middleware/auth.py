"""
Security middleware for Moneypenny API
Validates API Key for CustomGPT requests
"""

import os
from typing import Optional
from fastapi import Request, status
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse
from loguru import logger


class APIKeyMiddleware(BaseHTTPMiddleware):
    """
    Validates API Key for all requests to /api/v1/* endpoints
    
    Supports:
    - Header: X-API-Key
    - Header: Authorization: Bearer <key>
    """
    
    def __init__(self, app, api_key: str, enabled: bool = True):
        super().__init__(app)
        self.api_key = api_key
        self.enabled = enabled
        
    async def dispatch(self, request: Request, call_next):
        # Skip auth for health checks and docs
        if request.url.path in ["/health", "/docs", "/openapi.json", "/redoc", "/"]:
            return await call_next(request)
        
        # Only protect /api/v1/* endpoints
        if not request.url.path.startswith("/api/v1"):
            return await call_next(request)
        
        # If security disabled, allow all
        if not self.enabled:
            logger.warning(f"⚠️ SECURITY DISABLED - Request from {request.client.host}: {request.method} {request.url.path}")
            return await call_next(request)
        
        # Try to get API key from headers
        provided_key = self._extract_api_key(request)
        
        if not provided_key:
            # Log all X-* headers for debugging
            x_headers = {k: v for k, v in request.headers.items() if k.lower().startswith('x-')}
            auth_header = request.headers.get("Authorization", "")
            logger.warning(f"🔒 DENIED: No API key found. X-Headers: {x_headers}, Authorization: {auth_header[:20]}... from {request.client.host}: {request.method} {request.url.path}")
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={
                    "detail": "Missing API Key",
                    "error": "Provide X-API-Key header or Authorization: Bearer <key>"
                },
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        # Verify API key
        if provided_key != self.api_key:
            logger.warning(f"🔒 DENIED: Invalid API key from {request.client.host}: {request.method} {request.url.path}")
            return JSONResponse(
                status_code=status.HTTP_403_FORBIDDEN,
                content={"detail": "Invalid API Key"},
            )
        
        # Key is valid - log and proceed
        logger.info(f"✅ AUTHORIZED: {request.method} {request.url.path}")
        response = await call_next(request)
        return response
    
    @staticmethod
    def _extract_api_key(request: Request) -> Optional[str]:
        """Extract API key from request headers"""
        # Log all headers for debugging
        logger.debug(f"Headers received: {dict(request.headers)}")
        
        # Try X-API-Key header (case-insensitive via Starlette)
        api_key = request.headers.get("X-API-Key")
        if api_key:
            logger.debug(f"Found X-API-Key header")
            return api_key
        
        # Try x-api-key lowercase explicitly
        api_key = request.headers.get("x-api-key")
        if api_key:
            logger.debug(f"Found x-api-key (lowercase) header")
            return api_key
        
        # Try Authorization: Bearer header
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            logger.debug(f"Found Authorization Bearer header")
            return auth_header[7:]  # Remove "Bearer " prefix
        
        logger.debug(f"No API key found in any header")
        return None


def get_security_config():
    """Get security configuration from environment"""
    security_enabled = os.getenv("SECURITY_ENABLED", "true").lower() == "true"
    api_key = os.getenv("MONEYPENNY_API_KEY", "")
    
    if security_enabled and not api_key:
        logger.warning("⚠️ SECURITY_ENABLED=true but no MONEYPENNY_API_KEY set!")
        security_enabled = False
    
    return {
        "enabled": security_enabled,
        "api_key": api_key,
    }

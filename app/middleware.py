"""Request ID middleware for correlation and tracing."""

import re
import time
import uuid
from typing import Callable
import structlog
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

logger = structlog.get_logger(__name__)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Apply browser security headers to API and CORS responses."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response


# Pattern for safe request IDs (alphanumeric, underscore, hyphen, 1-64 chars)
SAFE_REQUEST_ID_PATTERN = re.compile(r"^[a-zA-Z0-9_-]{1,64}$")


class RequestIDMiddleware(BaseHTTPMiddleware):
    """Middleware that adds request ID correlation and tracing.
    
    - Generates or validates X-Request-ID header
    - Binds request_id to structlog context variables
    - Measures request duration
    - Adds request ID to response header
    - Emits request_completed event
    """
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Process request and add request ID tracking."""
        # Clear any existing context
        structlog.contextvars.clear_contextvars()
        
        # Get or generate request ID
        request_id = request.headers.get("X-Request-ID", "").strip()
        
        # Validate request ID format (safe characters only)
        if request_id and not SAFE_REQUEST_ID_PATTERN.match(request_id):
            # Invalid format: generate a new one
            request_id = None
        
        if not request_id:
            # Generate new request ID
            request_id = uuid.uuid4().hex
        
        # Bind request ID to context for all subsequent logs
        structlog.contextvars.bind_contextvars(request_id=request_id)
        
        # Measure request duration
        start_time = time.perf_counter()
        
        try:
            # Call the actual endpoint
            response = await call_next(request)
            
            # Add request ID to response header
            response.headers["X-Request-ID"] = request_id
            
            # Calculate duration
            duration_ms = (time.perf_counter() - start_time) * 1000
            
            # Log request completion
            logger.info(
                "request_completed",
                method=request.method,
                path=request.url.path,
                status_code=response.status_code,
                duration_ms=round(duration_ms, 2),
            )
            
            return response
        
        except Exception as exc:
            # Calculate duration even on error
            duration_ms = (time.perf_counter() - start_time) * 1000
            
            # Log the exception
            logger.exception(
                "request_failed",
                method=request.method,
                path=request.url.path,
                duration_ms=round(duration_ms, 2),
            )
            
            # Re-raise so FastAPI can handle it
            raise
        
        finally:
            # Clear context after request
            structlog.contextvars.clear_contextvars()

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
import structlog
from app.config import CORS_ORIGINS
from app.database import init_db
from app.logging_config import configure_logging
from app.middleware import RequestIDMiddleware, SecurityHeadersMiddleware
from app import routes

# Configure logging at application startup (before FastAPI initialization)
configure_logging()

logger = structlog.get_logger(__name__)

app = FastAPI(title="NetPulse", description="Network Monitoring Architecture")

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH"],
    allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
    expose_headers=["X-Request-ID"],
)
app.add_middleware(SecurityHeadersMiddleware)

# Add request ID middleware early in the chain
app.add_middleware(RequestIDMiddleware)


# Initialize database on startup
@app.on_event("startup")
def startup_event():
    """Initialize database tables on application startup."""
    init_db()


# Include routes
app.include_router(routes.router)


# Centralized exception handlers
@app.exception_handler(ValueError)
async def value_error_handler(request: Request, exc: ValueError):
    """Handle ValueError exceptions."""
    # Determine which error based on message
    if "already exists" in str(exc):
        logger.warning("device_already_exists", error_type="device_conflict")
        return JSONResponse(
            status_code=409,
            content={"detail": str(exc)}
        )
    elif "not found" in str(exc):
        logger.warning("device_not_found_error", error_type="device_not_found")
        return JSONResponse(
            status_code=404,
            content={"detail": str(exc)}
        )
    else:
        logger.warning("validation_error", error_type="validation")
        return JSONResponse(
            status_code=400,
            content={"detail": str(exc)}
        )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    """Handle Pydantic validation errors."""
    return JSONResponse(
        status_code=422,
        content={
            "detail": [
                {
                    "loc": error.get("loc", ()),
                    "msg": error.get("msg", "Invalid value"),
                    "type": error.get("type", "value_error"),
                }
                for error in exc.errors()
            ]
        },
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)

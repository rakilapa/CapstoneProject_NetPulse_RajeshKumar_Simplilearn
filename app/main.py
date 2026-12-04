from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from app.database import init_db
from app import routes

app = FastAPI(title="NetPulse", description="Network Monitoring Architecture")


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
        return JSONResponse(
            status_code=409,
            content={"detail": str(exc)}
        )
    elif "not found" in str(exc):
        return JSONResponse(
            status_code=404,
            content={"detail": str(exc)}
        )
    else:
        return JSONResponse(
            status_code=400,
            content={"detail": str(exc)}
        )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    """Handle Pydantic validation errors."""
    return JSONResponse(
        status_code=422,
        content={"detail": exc.errors()}
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)

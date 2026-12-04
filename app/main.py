from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from app.repository import InMemoryDeviceRepository
from app.service import DeviceService
from app import routes

app = FastAPI(title="NetPulse", description="Network Monitoring Architecture")

# Initialize repository and service
repository = InMemoryDeviceRepository()
service = None


def on_offline_alert(device_id: str):
    """Callback function when a device goes offline."""
    if service:
        service.record_alert(device_id, "offline", f"Device {device_id} changed status from online to offline")


service = DeviceService(repository, on_offline_alert=on_offline_alert)
routes.set_service(service)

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

from fastapi import APIRouter, HTTPException, status
from app.models import DeviceRegister, DeviceStatusUpdate, Device, Alert, DeviceSummary, ProbeResult
from app.service import DeviceService

router = APIRouter()
service: DeviceService = None


def set_service(device_service: DeviceService):
    """Set the service instance for the router."""
    global service
    service = device_service


@router.get("/health", response_model=dict, tags=["Health"])
async def health_check():
    """Health check endpoint."""
    return {"status": "ok"}


@router.post("/devices", response_model=Device, status_code=status.HTTP_201_CREATED, tags=["Devices"])
async def register_device(device_register: DeviceRegister):
    """Register a new device."""
    device = service.register_device(device_register)
    return device


@router.get("/devices/summary", response_model=DeviceSummary, tags=["Devices"])
async def get_devices_summary():
    """Get a summary of all devices."""
    summary = service.get_device_summary()
    return summary


@router.get("/devices", response_model=list[Device], tags=["Devices"])
async def list_devices():
    """List all registered devices."""
    devices = service.get_all_devices()
    return devices


@router.get("/devices/{device_id}", response_model=Device, tags=["Devices"])
async def get_device(device_id: str):
    """Get a specific device by ID."""
    device = service.get_device(device_id)
    if device is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Device not found")
    return device


@router.get("/devices/{device_id}/probe", response_model=ProbeResult, tags=["Devices"])
async def probe_device(device_id: str):
    """Simulate a probe of a device without changing its status."""
    try:
        result = await service.probe_device(device_id)
        return result
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.patch("/devices/{device_id}/status", response_model=Device, tags=["Devices"])
async def update_device_status(device_id: str, status_update: DeviceStatusUpdate):
    """Update device status."""
    device = service.update_device_status(device_id, status_update)
    return device


@router.get("/alerts", response_model=list[Alert], tags=["Alerts"])
async def list_alerts():
    """List all alerts."""
    alerts = service.get_all_alerts()
    return alerts

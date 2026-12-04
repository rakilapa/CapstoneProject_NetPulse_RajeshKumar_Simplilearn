"""Routes for NetPulse API - Using dependency injection for database session."""

from fastapi import APIRouter, HTTPException, status, Depends
from sqlalchemy.orm import Session
from app.models import DeviceRegister, DeviceStatusUpdate, Device, Alert, DeviceSummary, ProbeResult
from app.service import DeviceService
from app.sql_repository import SQLAlchemyDeviceRepository
from app.database import get_db

router = APIRouter()


def get_service(db: Session = Depends(get_db)) -> DeviceService:
    """Create a service with database-backed repository."""
    repository = SQLAlchemyDeviceRepository(db)
    
    def on_offline_alert(device_id: str):
        """Callback when device goes offline."""
        service.record_alert(device_id, "offline", f"Device {device_id} changed status from online to offline")
    
    service = DeviceService(repository, on_offline_alert=on_offline_alert)
    return service


@router.get("/health", response_model=dict, tags=["Health"])
async def health_check():
    """Health check endpoint."""
    return {"status": "ok"}


@router.post("/devices", response_model=Device, status_code=status.HTTP_201_CREATED, tags=["Devices"])
async def register_device(device_register: DeviceRegister, db: Session = Depends(get_db)):
    """Register a new device."""
    repository = SQLAlchemyDeviceRepository(db)
    
    def on_offline_alert(device_id: str):
        service.record_alert(device_id, "offline", f"Device {device_id} changed status from online to offline")
    
    service = DeviceService(repository, on_offline_alert=on_offline_alert)
    device = service.register_device(device_register)
    return device


@router.get("/devices/summary", response_model=DeviceSummary, tags=["Devices"])
async def get_devices_summary(db: Session = Depends(get_db)):
    """Get a summary of all devices."""
    repository = SQLAlchemyDeviceRepository(db)
    service = DeviceService(repository)
    summary = service.get_device_summary()
    return summary


@router.get("/devices", response_model=list[Device], tags=["Devices"])
async def list_devices(db: Session = Depends(get_db)):
    """List all registered devices."""
    repository = SQLAlchemyDeviceRepository(db)
    service = DeviceService(repository)
    devices = service.get_all_devices()
    return devices


@router.get("/devices/{device_id}", response_model=Device, tags=["Devices"])
async def get_device(device_id: str, db: Session = Depends(get_db)):
    """Get a specific device by ID."""
    repository = SQLAlchemyDeviceRepository(db)
    service = DeviceService(repository)
    device = service.get_device(device_id)
    if device is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Device not found")
    return device


@router.get("/devices/{device_id}/probe", response_model=ProbeResult, tags=["Devices"])
async def probe_device(device_id: str, db: Session = Depends(get_db)):
    """Simulate a probe of a device without changing its status."""
    try:
        repository = SQLAlchemyDeviceRepository(db)
        service = DeviceService(repository)
        result = await service.probe_device(device_id)
        return result
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.patch("/devices/{device_id}/status", response_model=Device, tags=["Devices"])
async def update_device_status(device_id: str, status_update: DeviceStatusUpdate, db: Session = Depends(get_db)):
    """Update device status."""
    repository = SQLAlchemyDeviceRepository(db)
    
    def on_offline_alert(device_id: str):
        service.record_alert(device_id, "offline", f"Device {device_id} changed status from online to offline")
    
    service = DeviceService(repository, on_offline_alert=on_offline_alert)
    device = service.update_device_status(device_id, status_update)
    return device


@router.get("/alerts", response_model=list[Alert], tags=["Alerts"])
async def list_alerts(db: Session = Depends(get_db)):
    """List all alerts."""
    repository = SQLAlchemyDeviceRepository(db)
    service = DeviceService(repository)
    alerts = service.get_all_alerts()
    return alerts

"""Routes for NetPulse API - Using dependency injection for database session."""

import structlog
from fastapi import APIRouter, HTTPException, status, Depends, Query
from sqlalchemy.orm import Session
from app.models import DeviceRegister, DeviceStatusUpdate, Device, Alert, DeviceSummary, ProbeResult
from app.service import DeviceService
from app.sql_repository import SQLAlchemyDeviceRepository
from app.database import get_db

router = APIRouter()
logger = structlog.get_logger(__name__)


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
    logger.info("device_registration_requested", device_id=device_register.device_id)
    device = service.register_device(device_register)
    logger.info("device_registered", device_id=device.device_id)
    return device


@router.get("/devices/summary", response_model=DeviceSummary, tags=["Devices"])
async def get_devices_summary(db: Session = Depends(get_db)):
    """Get a summary of all devices."""
    repository = SQLAlchemyDeviceRepository(db)
    service = DeviceService(repository)
    summary = service.get_device_summary()
    return summary


@router.get("/devices", response_model=list[Device], tags=["Devices"])
async def list_devices(
    device_status: str = Query(None, alias="status"),
    device_type: str = Query(None),
    search: str = Query(None),
    limit: int = Query(None),
    offset: int = Query(0),
    db: Session = Depends(get_db)
):
    """List all registered devices with optional filtering and pagination.
    
    Query parameters:
    - device_status: Filter by device status (online/offline)
    - device_type: Filter by device type (router/switch/server)
    - search: Search by device name or ID (substring, case-insensitive)
    - limit: Max results (1-100); default is all matches
    - offset: Skip this many results (0+)
    
    Returns: JSON list of matching devices, sorted by device_id
    """
    repository = SQLAlchemyDeviceRepository(db)
    service = DeviceService(repository)
    try:
        devices = repository.get_devices_filtered(
            status=device_status,
            device_type=device_type,
            search=search,
            limit=limit,
            offset=offset
        )
        logger.info("list_devices_called", filters={"status": device_status, "device_type": device_type, "search": search}, result_count=len(devices))
        return devices
    except ValueError as e:
        logger.warning("list_devices_invalid_params", error=str(e))
        raise HTTPException(status_code=422, detail=str(e))


@router.get("/devices/{device_id}", response_model=Device, tags=["Devices"])
async def get_device(device_id: str, db: Session = Depends(get_db)):
    """Get a specific device by ID."""
    repository = SQLAlchemyDeviceRepository(db)
    service = DeviceService(repository)
    device = service.get_device(device_id)
    if device is None:
        logger.warning("device_not_found", device_id=device_id)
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
        logger.info("offline_alert_created", device_id=device_id)
        service.record_alert(device_id, "offline", f"Device {device_id} changed status from online to offline")
    
    service = DeviceService(repository, on_offline_alert=on_offline_alert)
    device = service.update_device_status(device_id, status_update)
    logger.info("device_status_changed", device_id=device.device_id, new_status=device.status)
    return device


@router.get("/alerts", response_model=list[Alert], tags=["Alerts"])
async def list_alerts(db: Session = Depends(get_db)):
    """List all alerts."""
    repository = SQLAlchemyDeviceRepository(db)
    service = DeviceService(repository)
    alerts = service.get_all_alerts()
    return alerts

"""Routes for NetPulse API - Using dependency injection for database session."""

import structlog
from fastapi import APIRouter, HTTPException, status, Depends, Query
from sqlalchemy.orm import Session
from app.auth import get_current_user, require_admin, unauthorized
from app.database import UserORM
from app.models import (
    Alert,
    Device,
    DeviceAnalytics,
    DeviceRegister,
    DeviceStatusUpdate,
    DeviceSummary,
    ProbeResult,
)
from app.schemas import LoginRequest, TokenResponse, UserResponse
from app.security import create_access_token, verify_password
from app.service import DeviceService
from app.sql_repository import SQLAlchemyDeviceRepository
from app.database import get_db

router = APIRouter()
logger = structlog.get_logger(__name__)
DEFAULT_PAGE_SIZE = 20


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


@router.post(
    "/auth/login",
    response_model=TokenResponse,
    tags=["Authentication"],
)
async def login(login_request: LoginRequest, db: Session = Depends(get_db)):
    """Authenticate an active user and issue a short-lived access token."""
    user = db.query(UserORM).filter(UserORM.username == login_request.username).first()
    if user is None:
        verify_password(login_request.password, "")
        raise unauthorized()

    password_is_valid = verify_password(
        login_request.password,
        user.hashed_password,
    )
    if not password_is_valid or not user.is_active:
        raise unauthorized()

    access_token, expires_in = create_access_token(user.username)
    return TokenResponse(access_token=access_token, expires_in=expires_in)


@router.get(
    "/auth/me",
    response_model=UserResponse,
    tags=["Authentication"],
)
async def get_profile(user: UserORM = Depends(get_current_user)):
    """Return safe profile fields for the authenticated account."""
    return user


@router.post("/devices", response_model=Device, status_code=status.HTTP_201_CREATED, tags=["Devices"])
async def register_device(
    device_register: DeviceRegister,
    db: Session = Depends(get_db),
    _admin_user: UserORM = Depends(require_admin),
):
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
async def get_devices_summary(
    db: Session = Depends(get_db),
    _user: UserORM = Depends(get_current_user),
):
    """Get a summary of all devices."""
    repository = SQLAlchemyDeviceRepository(db)
    service = DeviceService(repository)
    summary = service.get_device_summary()
    return summary


@router.get("/devices", response_model=list[Device], tags=["Devices"])
async def list_devices(
    status_filter: str | None = Query(default=None, alias="status"),
    device_type: str | None = None,
    search: str | None = None,
    limit: int | None = Query(default=None, ge=1, le=100),
    offset: int | None = Query(default=None, ge=0),
    db: Session = Depends(get_db),
    _user: UserORM = Depends(get_current_user),
):
    """List registered devices with optional filtering and pagination."""
    repository = SQLAlchemyDeviceRepository(db)
    service = DeviceService(repository)
    effective_limit = limit
    if offset is not None and effective_limit is None:
        effective_limit = DEFAULT_PAGE_SIZE
    devices = service.get_all_devices(
        status=status_filter,
        device_type=device_type,
        search=search,
        limit=effective_limit,
        offset=offset or 0,
    )
    return devices


@router.get(
    "/analytics/devices",
    response_model=DeviceAnalytics,
    tags=["Analytics"],
)
async def get_device_analytics(
    db: Session = Depends(get_db),
    _user: UserORM = Depends(get_current_user),
):
    """Get read-only device and alert analytics."""
    analytics = SQLAlchemyDeviceRepository(db).get_device_analytics()
    logger.info(
        "device_analytics_retrieved",
        total_devices=analytics.summary.total_devices,
        total_alerts=analytics.summary.total_alerts,
    )
    return analytics


@router.get("/devices/{device_id}", response_model=Device, tags=["Devices"])
async def get_device(
    device_id: str,
    db: Session = Depends(get_db),
    _user: UserORM = Depends(get_current_user),
):
    """Get a specific device by ID."""
    repository = SQLAlchemyDeviceRepository(db)
    service = DeviceService(repository)
    device = service.get_device(device_id)
    if device is None:
        logger.warning("device_not_found", device_id=device_id)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Device not found")
    return device


@router.get("/devices/{device_id}/probe", response_model=ProbeResult, tags=["Devices"])
async def probe_device(
    device_id: str,
    db: Session = Depends(get_db),
    _user: UserORM = Depends(get_current_user),
):
    """Simulate a probe of a device without changing its status."""
    try:
        repository = SQLAlchemyDeviceRepository(db)
        service = DeviceService(repository)
        result = await service.probe_device(device_id)
        return result
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.patch("/devices/{device_id}/status", response_model=Device, tags=["Devices"])
async def update_device_status(
    device_id: str,
    status_update: DeviceStatusUpdate,
    db: Session = Depends(get_db),
    _admin_user: UserORM = Depends(require_admin),
):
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
async def list_alerts(
    db: Session = Depends(get_db),
    _user: UserORM = Depends(get_current_user),
):
    """List all alerts."""
    repository = SQLAlchemyDeviceRepository(db)
    service = DeviceService(repository)
    alerts = service.get_all_alerts()
    return alerts

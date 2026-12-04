"""SQLAlchemy-based repository implementation."""

from typing import Optional
import uuid
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from app.models import Device, Alert
from app.database import DeviceORM, AlertORM


class SQLAlchemyDeviceRepository:
    """Database-backed repository using SQLAlchemy ORM."""
    
    def __init__(self, db: Session):
        """Initialize with database session."""
        self.db = db
    
    def add_device(self, device: Device) -> Device:
        """Add a new device to the database."""
        # Check if device already exists
        existing = self.db.query(DeviceORM).filter(
            DeviceORM.device_id == device.device_id
        ).first()
        
        if existing:
            raise ValueError(f"Device {device.device_id} already exists")
        
        # Create ORM instance
        db_device = DeviceORM(
            device_id=device.device_id,
            name=device.name,
            device_type=device.device_type,
            ipv4_address=device.ipv4_address,
            status=device.status
        )
        
        self.db.add(db_device)
        self.db.commit()
        self.db.refresh(db_device)
        
        # Convert back to Pydantic model
        return Device(
            device_id=db_device.device_id,
            name=db_device.name,
            device_type=db_device.device_type,
            ipv4_address=db_device.ipv4_address,
            status=db_device.status
        )
    
    def get_device(self, device_id: str) -> Optional[Device]:
        """Retrieve a device by ID."""
        db_device = self.db.query(DeviceORM).filter(
            DeviceORM.device_id == device_id
        ).first()
        
        if not db_device:
            return None
        
        return Device(
            device_id=db_device.device_id,
            name=db_device.name,
            device_type=db_device.device_type,
            ipv4_address=db_device.ipv4_address,
            status=db_device.status
        )
    
    def update_device_status(self, device_id: str, status: str) -> Device:
        """Update device status and return the updated device."""
        db_device = self.db.query(DeviceORM).filter(
            DeviceORM.device_id == device_id
        ).first()
        
        if not db_device:
            raise ValueError(f"Device {device_id} not found")
        
        db_device.status = status
        self.db.commit()
        self.db.refresh(db_device)
        
        return Device(
            device_id=db_device.device_id,
            name=db_device.name,
            device_type=db_device.device_type,
            ipv4_address=db_device.ipv4_address,
            status=db_device.status
        )
    
    def get_all_devices(self) -> list:
        """Get all devices from the database."""
        db_devices = self.db.query(DeviceORM).all()
        
        return [
            Device(
                device_id=db_device.device_id,
                name=db_device.name,
                device_type=db_device.device_type,
                ipv4_address=db_device.ipv4_address,
                status=db_device.status
            )
            for db_device in db_devices
        ]
    
    def get_devices_filtered(self, status: Optional[str] = None, device_type: Optional[str] = None, 
                            search: Optional[str] = None, limit: Optional[int] = None, 
                            offset: int = 0, default_page_size: int = 50) -> list:
        """Get devices with optional filtering, searching and pagination.
        
        Args:
            status: Filter by device status (online/offline)
            device_type: Filter by device type (router/switch/server)
            search: Search by device name or ID (case-insensitive substring match)
            limit: Max number of results (1-100)
            offset: Number of results to skip (0+)
            default_page_size: Default limit if only offset is provided
        
        Returns:
            List of matching Device models
        
        Raises:
            ValueError: If limit is 0, > 100, or offset is negative
        """
        # Validate limit and offset
        if limit is not None:
            if limit == 0 or limit > 100:
                raise ValueError("limit must be between 1 and 100")
        if offset < 0:
            raise ValueError("offset must be non-negative")
        
        # Build query
        query = self.db.query(DeviceORM)
        
        # Apply filters
        if status:
            query = query.filter(DeviceORM.status == status)
        if device_type:
            query = query.filter(DeviceORM.device_type == device_type)
        if search:
            # Search in device_id and name (case-insensitive)
            search_pattern = f"%{search}%"
            query = query.filter(
                (DeviceORM.device_id.ilike(search_pattern)) |
                (DeviceORM.name.ilike(search_pattern))
            )
        
        # Sort by device_id
        query = query.order_by(DeviceORM.device_id)
        
        # Apply pagination
        if limit is not None:
            # If limit is specified, use it with offset
            query = query.offset(offset).limit(limit)
        elif offset > 0:
            # If only offset is specified, use default page size
            query = query.offset(offset).limit(default_page_size)
        
        # Execute query and convert to Pydantic models
        db_devices = query.all()
        return [
            Device(
                device_id=db_device.device_id,
                name=db_device.name,
                device_type=db_device.device_type,
                ipv4_address=db_device.ipv4_address,
                status=db_device.status
            )
            for db_device in db_devices
        ]
    
    def add_alert(self, alert: Alert) -> Alert:
        """Add an alert to the database."""
        # Generate unique ID for alert
        alert_id = str(uuid.uuid4())
        
        db_alert = AlertORM(
            id=alert_id,
            device_id=alert.device_id,
            alert_type=alert.alert_type,
            message=alert.message,
            timestamp=alert.timestamp
        )
        
        self.db.add(db_alert)
        self.db.commit()
        self.db.refresh(db_alert)
        
        return Alert(
            device_id=db_alert.device_id,
            alert_type=db_alert.alert_type,
            message=db_alert.message,
            timestamp=db_alert.timestamp
        )
    
    def get_all_alerts(self) -> list:
        """Get all alerts from the database."""
        db_alerts = self.db.query(AlertORM).all()
        
        return [
            Alert(
                device_id=db_alert.device_id,
                alert_type=db_alert.alert_type,
                message=db_alert.message,
                timestamp=db_alert.timestamp
            )
            for db_alert in db_alerts
        ]

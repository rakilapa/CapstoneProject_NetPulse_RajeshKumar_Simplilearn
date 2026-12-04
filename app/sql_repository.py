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

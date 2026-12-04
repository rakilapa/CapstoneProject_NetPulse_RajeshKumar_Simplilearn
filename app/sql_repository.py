"""SQLAlchemy-based repository implementation."""

from typing import Optional
import uuid
from datetime import datetime, timezone
from sqlalchemy import and_, case, func, or_
from sqlalchemy.orm import Session
from app.models import (
    Device,
    Alert,
    DeviceAlertAnalytics,
    DeviceAnalytics,
    DeviceAnalyticsSummary,
    DeviceTypeAnalytics,
    LatestDeviceAlert,
)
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
            name=device.name or device.device_id,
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
            status=db_device.status,
            name=db_device.name or db_device.device_id,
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
            status=db_device.status,
            name=db_device.name or db_device.device_id,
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
            status=db_device.status,
            name=db_device.name or db_device.device_id,
        )
    
    def get_all_devices(
        self,
        status: Optional[str] = None,
        device_type: Optional[str] = None,
        search: Optional[str] = None,
        limit: Optional[int] = None,
        offset: int = 0,
    ) -> list[Device]:
        """Get devices matching optional filters and pagination."""
        query = self.db.query(DeviceORM)
        if status is not None:
            query = query.filter(DeviceORM.status == status)
        if device_type is not None:
            query = query.filter(DeviceORM.device_type == device_type)
        if search:
            pattern = f"%{search}%"
            query = query.filter(
                (DeviceORM.device_id.ilike(pattern))
                | (DeviceORM.name.ilike(pattern))
                | (DeviceORM.device_type.ilike(pattern))
                | (DeviceORM.ipv4_address.ilike(pattern))
            )
        query = query.order_by(DeviceORM.device_id)
        if offset:
            query = query.offset(offset)
        if limit is not None:
            query = query.limit(limit)
        db_devices = query.all()
        
        return [
            Device(
                device_id=db_device.device_id,
                device_type=db_device.device_type,
                ipv4_address=db_device.ipv4_address,
                status=db_device.status,
                name=db_device.name or db_device.device_id,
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

    def get_device_analytics(self) -> DeviceAnalytics:
        """Return aggregate device and alert analytics without modifying data."""
        total_devices = self.db.query(func.count(DeviceORM.device_id)).scalar() or 0
        online_devices = (
            self.db.query(func.count(DeviceORM.device_id))
            .filter(DeviceORM.status == "online")
            .scalar()
            or 0
        )
        offline_devices = (
            self.db.query(func.count(DeviceORM.device_id))
            .filter(DeviceORM.status == "offline")
            .scalar()
            or 0
        )

        grouped_types = (
            self.db.query(
                DeviceORM.device_type.label("device_type"),
                func.count(DeviceORM.device_id).label("total_devices"),
                func.sum(
                    case((DeviceORM.status == "online", 1), else_=0)
                ).label("online_count"),
                func.sum(
                    case((DeviceORM.status == "offline", 1), else_=0)
                ).label("offline_count"),
            )
            .filter(
                and_(
                    DeviceORM.device_type.is_not(None),
                    or_(
                        DeviceORM.status == "online",
                        DeviceORM.status == "offline",
                    ),
                )
            )
            .group_by(DeviceORM.device_type)
            .order_by(DeviceORM.device_type)
            .all()
        )
        type_counts = {
            row.device_type: {
                "total_devices": int(row.total_devices),
                "online_count": int(row.online_count or 0),
                "offline_count": int(row.offline_count or 0),
            }
            for row in grouped_types
        }
        for device_type in ("router", "switch", "server"):
            type_counts.setdefault(
                device_type,
                {"total_devices": 0, "online_count": 0, "offline_count": 0},
            )
        devices_by_type = [
            DeviceTypeAnalytics(device_type=device_type, **counts)
            for device_type, counts in sorted(type_counts.items())
        ]

        total_alerts = self.db.query(func.count(AlertORM.id)).scalar() or 0
        alert_counts = (
            self.db.query(
                DeviceORM.device_id.label("device_id"),
                DeviceORM.name.label("device_name"),
                func.count(AlertORM.id).label("alert_count"),
                func.max(AlertORM.timestamp).label("latest_alert_at"),
            )
            .outerjoin(AlertORM, AlertORM.device_id == DeviceORM.device_id)
            .group_by(DeviceORM.device_id, DeviceORM.name)
            .order_by(DeviceORM.device_id)
            .all()
        )
        alert_counts_by_device = [
            DeviceAlertAnalytics(
                device_id=row.device_id,
                device_name=row.device_name or row.device_id,
                alert_count=int(row.alert_count),
                latest_alert_at=row.latest_alert_at,
            )
            for row in alert_counts
        ]

        repeated_rows = (
            self.db.query(
                DeviceORM.device_id.label("device_id"),
                DeviceORM.name.label("device_name"),
                func.count(AlertORM.id).label("alert_count"),
                func.max(AlertORM.timestamp).label("latest_alert_at"),
            )
            .outerjoin(AlertORM, AlertORM.device_id == DeviceORM.device_id)
            .group_by(DeviceORM.device_id, DeviceORM.name)
            .having(func.count(AlertORM.id) > 1)
            .order_by(func.count(AlertORM.id).desc(), DeviceORM.device_id)
            .all()
        )
        repeated_alert_devices = [
            DeviceAlertAnalytics(
                device_id=row.device_id,
                device_name=row.device_name or row.device_id,
                alert_count=int(row.alert_count),
                latest_alert_at=row.latest_alert_at,
            )
            for row in repeated_rows
        ]

        ranked_alerts = (
            self.db.query(
                AlertORM.id.label("id"),
                AlertORM.device_id.label("device_id"),
                AlertORM.alert_type.label("alert_type"),
                AlertORM.message.label("message"),
                AlertORM.timestamp.label("timestamp"),
                func.row_number()
                .over(
                    order_by=(
                        AlertORM.timestamp.desc(),
                        AlertORM.created_at.desc(),
                        AlertORM.id.desc(),
                    )
                )
                .label("alert_rank"),
            )
            .subquery()
        )
        latest_rows = (
            self.db.query(
                ranked_alerts.c.id,
                ranked_alerts.c.device_id,
                DeviceORM.name.label("device_name"),
                ranked_alerts.c.alert_type,
                ranked_alerts.c.message,
                ranked_alerts.c.timestamp,
            )
            .join(DeviceORM, DeviceORM.device_id == ranked_alerts.c.device_id)
            .filter(ranked_alerts.c.alert_rank <= 10)
            .order_by(ranked_alerts.c.alert_rank)
            .all()
        )
        latest_alerts = [
            LatestDeviceAlert(
                id=row.id,
                device_id=row.device_id,
                device_name=row.device_name or row.device_id,
                alert_type=row.alert_type,
                message=row.message,
                timestamp=row.timestamp,
            )
            for row in latest_rows
        ]

        return DeviceAnalytics(
            summary=DeviceAnalyticsSummary(
                total_devices=int(total_devices),
                online_devices=int(online_devices),
                offline_devices=int(offline_devices),
                total_alerts=int(total_alerts),
                repeated_alert_device_count=len(repeated_alert_devices),
            ),
            devices_by_type=devices_by_type,
            alert_counts_by_device=alert_counts_by_device,
            repeated_alert_devices=repeated_alert_devices,
            latest_alerts=latest_alerts,
        )

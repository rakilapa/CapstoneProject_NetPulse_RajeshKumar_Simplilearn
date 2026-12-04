from typing import Optional, Callable
from datetime import datetime, timezone
import asyncio
import random
from app.models import Device, Alert, DeviceRegister, DeviceStatusUpdate, DeviceSummary, ProbeResult
from app.repository import InMemoryDeviceRepository


class DeviceService:
    """Service layer that implements business rules."""
    
    def __init__(self, repository: InMemoryDeviceRepository, 
                 on_offline_alert: Optional[Callable[[str], None]] = None):
        self.repository = repository
        self.on_offline_alert = on_offline_alert
    
    def register_device(self, device_register: DeviceRegister) -> Device:
        """Register a new device in the system."""
        device = Device(
            device_id=device_register.device_id,
            device_type=device_register.device_type,
            ipv4_address=device_register.ipv4_address,
            status="online",
            name=device_register.name or device_register.device_id,
        )
        return self.repository.add_device(device)
    
    def get_device(self, device_id: str) -> Optional[Device]:
        """Retrieve a device by ID."""
        return self.repository.get_device(device_id)
    
    def get_all_devices(
        self,
        status: Optional[str] = None,
        device_type: Optional[str] = None,
        search: Optional[str] = None,
        limit: Optional[int] = None,
        offset: int = 0,
    ) -> list[Device]:
        """Get registered devices matching optional filters and pagination."""
        return self.repository.get_all_devices(
            status=status,
            device_type=device_type,
            search=search,
            limit=limit,
            offset=offset,
        )
    
    def update_device_status(self, device_id: str, status_update: DeviceStatusUpdate) -> Device:
        """Update device status and trigger alert logic if transitioning to offline."""
        device = self.repository.get_device(device_id)
        if device is None:
            raise ValueError(f"Device {device_id} not found")
        
        old_status = device.status
        new_status = status_update.status
        
        # Update the status
        updated_device = self.repository.update_device_status(device_id, new_status)
        
        # Trigger alert if transitioning from online to offline
        if old_status == "online" and new_status == "offline":
            if self.on_offline_alert:
                self.on_offline_alert(device_id)
        
        return updated_device
    
    def get_all_alerts(self) -> list:
        """Get all alerts."""
        return self.repository.get_all_alerts()
    
    def record_alert(self, device_id: str, alert_type: str, message: str) -> Alert:
        """Record an alert in the system."""
        alert = Alert(
            device_id=device_id,
            alert_type=alert_type,
            message=message,
            timestamp=datetime.now(timezone.utc).isoformat()
        )
        return self.repository.add_alert(alert)
    
    def get_device_summary(self) -> DeviceSummary:
        """Get a summary of all devices and their statuses."""
        devices = self.get_all_devices()
        
        total = len(devices)
        online_count = sum(1 for d in devices if d.status == "online")
        offline_count = sum(1 for d in devices if d.status == "offline")
        
        # Get unique device types using set
        device_types = sorted(set(d.device_type for d in devices))
        
        return DeviceSummary(
            total_devices=total,
            online_count=online_count,
            offline_count=offline_count,
            device_types=device_types
        )
    
    async def probe_device(self, device_id: str) -> ProbeResult:
        """Simulate a probe of a device without changing its status."""
        device = self.get_device(device_id)
        if device is None:
            raise ValueError(f"Device {device_id} not found")
        
        # Simulate async network wait (100-500ms)
        await asyncio.sleep(random.uniform(0.1, 0.5))
        
        # Simulated probe result based on current status
        reachable = device.status == "online"
        response_time = random.uniform(5, 50)  # Simulated milliseconds
        
        return ProbeResult(
            device_id=device_id,
            status=device.status,
            response_time_ms=response_time,
            reachable=reachable
        )

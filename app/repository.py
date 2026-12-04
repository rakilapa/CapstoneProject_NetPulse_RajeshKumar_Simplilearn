from typing import Optional, List, Dict, Protocol
from app.models import Device, Alert


class DeviceRepository(Protocol):
    """Protocol (interface) for device and alert repository."""
    
    def add_device(self, device: Device) -> Device:
        """Add a new device to the repository."""
        ...
    
    def get_device(self, device_id: str) -> Optional[Device]:
        """Retrieve a device by ID."""
        ...
    
    def get_all_devices(
        self,
        status: Optional[str] = None,
        device_type: Optional[str] = None,
        search: Optional[str] = None,
        limit: Optional[int] = None,
        offset: int = 0,
    ) -> List[Device]:
        """Retrieve all devices."""
        ...
    
    def update_device_status(self, device_id: str, status: str) -> Device:
        """Update the status of a device."""
        ...
    
    def add_alert(self, alert: Alert) -> Alert:
        """Add an alert to the repository."""
        ...
    
    def get_all_alerts(self) -> List[Alert]:
        """Retrieve all alerts."""
        ...


class InMemoryDeviceRepository:
    """In-memory repository for storing devices and alerts."""
    
    def __init__(self):
        self.devices: Dict[str, Device] = {}
        self.alerts: List[Alert] = []
    
    def add_device(self, device: Device) -> Device:
        """Add a new device to the repository."""
        if device.device_id in self.devices:
            raise ValueError(f"Device {device.device_id} already exists")
        self.devices[device.device_id] = device
        return device
    
    def get_device(self, device_id: str) -> Optional[Device]:
        """Retrieve a device by ID."""
        return self.devices.get(device_id)
    
    def get_all_devices(
        self,
        status: Optional[str] = None,
        device_type: Optional[str] = None,
        search: Optional[str] = None,
        limit: Optional[int] = None,
        offset: int = 0,
    ) -> List[Device]:
        """Retrieve devices matching optional filters and pagination."""
        devices = sorted(self.devices.values(), key=lambda device: device.device_id)
        if status is not None:
            devices = [device for device in devices if device.status == status]
        if device_type is not None:
            devices = [device for device in devices if device.device_type == device_type]
        if search:
            query = search.casefold()
            devices = [
                device for device in devices
                if query in " ".join(
                    (device.device_id, device.name, device.device_type, device.ipv4_address)
                ).casefold()
            ]
        if offset:
            devices = devices[offset:]
        if limit is not None:
            devices = devices[:limit]
        return devices
    
    def update_device_status(self, device_id: str, status: str) -> Device:
        """Update the status of a device."""
        if device_id not in self.devices:
            raise ValueError(f"Device {device_id} not found")
        self.devices[device_id].status = status
        return self.devices[device_id]
    
    def add_alert(self, alert: Alert) -> Alert:
        """Add an alert to the repository."""
        self.alerts.append(alert)
        return alert
    
    def get_all_alerts(self) -> List[Alert]:
        """Retrieve all alerts."""
        return self.alerts.copy()

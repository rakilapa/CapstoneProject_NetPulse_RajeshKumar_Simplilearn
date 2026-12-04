import pytest
from app.repository import InMemoryDeviceRepository
from app.service import DeviceService
from app.models import Device, DeviceRegister, DeviceStatusUpdate, Alert


@pytest.fixture
def repository():
    """Create a fresh repository for each test."""
    return InMemoryDeviceRepository()


@pytest.fixture
def service(repository):
    """Create a service with a fresh repository and alert tracking."""
    def on_offline(device_id: str):
        # Create alert via the service's record_alert method
        pass  # Will be called by DeviceService
    
    svc = DeviceService(repository, on_offline_alert=None)
    # Store original record_alert for recording alerts
    original_record_alert = svc.record_alert
    
    def record_alert_with_callback(device_id: str, alert_type: str, message: str):
        return original_record_alert(device_id, alert_type, message)
    
    # Create new on_offline callback that actually creates alerts
    def create_offline_alert(device_id: str):
        record_alert_with_callback(device_id, "offline", f"Device {device_id} changed status from online to offline")
    
    # Reinitialize service with the callback
    svc = DeviceService(repository, on_offline_alert=create_offline_alert)
    return svc


class TestDeviceRegistration:
    """Test device registration functionality."""
    
    def test_register_device(self, service):
        """Test registering a new device."""
        device_data = DeviceRegister(
            device_id="RTR-101",
            device_type="router",
            ipv4_address="192.168.1.1"
        )
        device = service.register_device(device_data)
        
        assert device.device_id == "RTR-101"
        assert device.device_type == "router"
        assert device.ipv4_address == "192.168.1.1"
        assert device.status == "online"
    
    def test_duplicate_device_raises_error(self, service):
        """Test that registering a device with duplicate ID raises error."""
        device_data = DeviceRegister(
            device_id="RTR-101",
            device_type="router",
            ipv4_address="192.168.1.1"
        )
        service.register_device(device_data)
        
        with pytest.raises(ValueError, match="already exists"):
            service.register_device(device_data)
    
    def test_get_device(self, service):
        """Test retrieving a device."""
        device_data = DeviceRegister(
            device_id="RTR-101",
            device_type="router",
            ipv4_address="192.168.1.1"
        )
        service.register_device(device_data)
        device = service.get_device("RTR-101")
        
        assert device is not None
        assert device.device_id == "RTR-101"
    
    def test_get_nonexistent_device(self, service):
        """Test retrieving a nonexistent device returns None."""
        device = service.get_device("NONEXISTENT")
        assert device is None


class TestStatusUpdate:
    """Test device status update functionality."""
    
    def test_update_device_status(self, service):
        """Test updating device status."""
        device_data = DeviceRegister(
            device_id="RTR-101",
            device_type="router",
            ipv4_address="192.168.1.1"
        )
        service.register_device(device_data)
        
        status_update = DeviceStatusUpdate(status="offline")
        updated_device = service.update_device_status("RTR-101", status_update)
        
        assert updated_device.status == "offline"
    
    def test_update_nonexistent_device_raises_error(self, service):
        """Test updating nonexistent device raises error."""
        status_update = DeviceStatusUpdate(status="offline")
        
        with pytest.raises(ValueError, match="not found"):
            service.update_device_status("NONEXISTENT", status_update)


class TestOfflineAlerts:
    """Test offline alert functionality."""
    
    def test_online_to_offline_triggers_alert(self, service):
        """Test that transitioning from online to offline triggers an alert."""
        device_data = DeviceRegister(
            device_id="RTR-101",
            device_type="router",
            ipv4_address="192.168.1.1"
        )
        service.register_device(device_data)
        
        status_update = DeviceStatusUpdate(status="offline")
        service.update_device_status("RTR-101", status_update)
        
        alerts = service.get_all_alerts()
        assert len(alerts) == 1
        assert alerts[0].device_id == "RTR-101"
        assert alerts[0].alert_type == "offline"
    
    def test_offline_to_offline_no_alert(self, service):
        """Test that staying offline does not trigger another alert."""
        device_data = DeviceRegister(
            device_id="RTR-101",
            device_type="router",
            ipv4_address="192.168.1.1"
        )
        service.register_device(device_data)
        
        status_update = DeviceStatusUpdate(status="offline")
        service.update_device_status("RTR-101", status_update)
        
        alerts_after_first = len(service.get_all_alerts())
        
        # Update again while offline
        service.update_device_status("RTR-101", status_update)
        
        alerts_after_second = len(service.get_all_alerts())
        assert alerts_after_first == alerts_after_second == 1
    
    def test_online_to_online_no_alert(self, service):
        """Test that staying online does not trigger an alert."""
        device_data = DeviceRegister(
            device_id="RTR-101",
            device_type="router",
            ipv4_address="192.168.1.1"
        )
        service.register_device(device_data)
        
        status_update = DeviceStatusUpdate(status="online")
        service.update_device_status("RTR-101", status_update)
        
        alerts = service.get_all_alerts()
        assert len(alerts) == 0


class TestListOperations:
    """Test list operations."""
    
    def test_get_all_devices(self, service):
        """Test retrieving all devices."""
        for i in range(3):
            device_data = DeviceRegister(
                device_id=f"RTR-{i:03d}",
                device_type="router",
                ipv4_address=f"192.168.1.{i}"
            )
            service.register_device(device_data)
        
        devices = service.get_all_devices()
        assert len(devices) == 3
    
    def test_get_all_alerts(self, service):
        """Test retrieving all alerts."""
        device_data = DeviceRegister(
            device_id="RTR-101",
            device_type="router",
            ipv4_address="192.168.1.1"
        )
        service.register_device(device_data)
        
        status_update = DeviceStatusUpdate(status="offline")
        service.update_device_status("RTR-101", status_update)
        
        alerts = service.get_all_alerts()
        assert len(alerts) == 1

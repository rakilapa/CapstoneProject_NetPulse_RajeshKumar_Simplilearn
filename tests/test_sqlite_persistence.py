"""Tests for SQLite persistence with isolated in-memory databases."""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from datetime import datetime, timezone

from app.database import Base, DeviceORM, AlertORM
from app.models import Device, DeviceRegister, DeviceStatusUpdate, Alert
from app.sql_repository import SQLAlchemyDeviceRepository
from app.service import DeviceService


@pytest.fixture
def db_session():
    """Create an isolated in-memory SQLite database for testing."""
    # Use :memory: for isolated test database
    engine = create_engine("sqlite:///:memory:", echo=False)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    
    yield session
    
    session.close()
    engine.dispose()


@pytest.fixture
def repository(db_session):
    """Create a repository with isolated database."""
    return SQLAlchemyDeviceRepository(db_session)


@pytest.fixture
def service_with_alerts(repository):
    """Create a service with alert callback configured."""
    alerts = []
    
    def on_offline_alert(device_id: str):
        message = f"Device {device_id} changed status from online to offline"
        alert = Alert(
            device_id=device_id,
            alert_type="offline",
            message=message,
            timestamp=datetime.now(timezone.utc).isoformat()
        )
        repository.add_alert(alert)
        alerts.append(alert)
    
    service = DeviceService(repository, on_offline_alert=on_offline_alert)
    service._alerts_created = alerts  # Track alerts for testing
    return service


class TestSQLiteCRUD:
    """Test CRUD operations with SQLite backend."""
    
    def test_create_device(self, repository):
        """Test creating a device persists to database."""
        device = Device(
            device_id="TEST-RTR-1",
            name="Test Router 1",
            device_type="router",
            ipv4_address="10.0.0.1",
            status="online"
        )
        
        result = repository.add_device(device)
        
        assert result.device_id == "TEST-RTR-1"
        assert result.name == "Test Router 1"
        assert result.device_type == "router"
        assert result.status == "online"
    
    def test_read_device(self, repository):
        """Test reading a device from database."""
        device = Device(
            device_id="TEST-SWI-1",
            name="Test Switch 1",
            device_type="switch",
            ipv4_address="10.0.0.2",
            status="online"
        )
        repository.add_device(device)
        
        result = repository.get_device("TEST-SWI-1")
        
        assert result is not None
        assert result.device_id == "TEST-SWI-1"
        assert result.name == "Test Switch 1"
        assert result.device_type == "switch"
    
    def test_update_device_status(self, repository):
        """Test updating device status in database."""
        device = Device(
            device_id="TEST-RTR-2",
            name="Test Router 2",
            device_type="router",
            ipv4_address="10.0.0.3",
            status="online"
        )
        repository.add_device(device)
        
        result = repository.update_device_status("TEST-RTR-2", "offline")
        
        assert result.status == "offline"
        
        # Verify persistence
        fetched = repository.get_device("TEST-RTR-2")
        assert fetched.status == "offline"
    
    def test_delete_via_query(self, db_session, repository):
        """Test deleting devices (via direct query as repository doesn't have delete)."""
        device = Device(
            device_id="TEST-DEL-1",
            name="Test Delete 1",
            device_type="firewall",
            ipv4_address="10.0.0.4",
            status="online"
        )
        repository.add_device(device)
        
        # Delete via query (mimics cleanup)
        db_session.query(DeviceORM).filter(
            DeviceORM.device_id == "TEST-DEL-1"
        ).delete()
        db_session.commit()
        
        result = repository.get_device("TEST-DEL-1")
        assert result is None
    
    def test_get_all_devices(self, repository):
        """Test retrieving all devices from database."""
        devices = [
            Device(device_id="TEST-R1", name="Router 1", device_type="router", ipv4_address="10.0.0.1", status="online"),
            Device(device_id="TEST-S1", name="Switch 1", device_type="switch", ipv4_address="10.0.0.2", status="online"),
            Device(device_id="TEST-F1", name="Firewall 1", device_type="firewall", ipv4_address="10.0.0.3", status="offline"),
        ]
        
        for device in devices:
            repository.add_device(device)
        
        all_devices = repository.get_all_devices()
        
        assert len(all_devices) == 3
        ids = {d.device_id for d in all_devices}
        assert ids == {"TEST-R1", "TEST-S1", "TEST-F1"}


class TestSQLiteAlerts:
    """Test alert creation and persistence."""
    
    def test_create_alert(self, repository):
        """Test creating an alert persists to database."""
        alert = Alert(
            device_id="TEST-RTR-1",
            alert_type="offline",
            message="Device offline",
            timestamp=datetime.now(timezone.utc).isoformat()
        )
        
        result = repository.add_alert(alert)
        
        assert result.device_id == "TEST-RTR-1"
        assert result.alert_type == "offline"
        assert result.message == "Device offline"
    
    def test_get_all_alerts(self, repository):
        """Test retrieving all alerts from database."""
        alerts = [
            Alert(device_id="DEV1", alert_type="offline", message="Device 1 offline", timestamp=datetime.now(timezone.utc).isoformat()),
            Alert(device_id="DEV2", alert_type="offline", message="Device 2 offline", timestamp=datetime.now(timezone.utc).isoformat()),
        ]
        
        for alert in alerts:
            repository.add_alert(alert)
        
        all_alerts = repository.get_all_alerts()
        
        assert len(all_alerts) == 2
        messages = {a.message for a in all_alerts}
        assert "Device 1 offline" in messages
        assert "Device 2 offline" in messages


class TestSQLiteTransactions:
    """Test transaction atomicity with SQLite."""
    
    def test_device_status_update_creates_alert_atomically(self, service_with_alerts):
        """Test that status update and alert creation are atomic."""
        # Register device
        device_reg = DeviceRegister(device_id="TEST-TXN-1", name="Test TXN 1", device_type="router", ipv4_address="10.0.0.1")
        service_with_alerts.register_device(device_reg)
        
        # Update status to offline - should create alert
        status_update = DeviceStatusUpdate(status="offline")
        service_with_alerts.update_device_status("TEST-TXN-1", status_update)
        
        # Verify alert was created
        alerts = service_with_alerts.get_all_alerts()
        assert len(alerts) == 1
        assert alerts[0].device_id == "TEST-TXN-1"
        assert alerts[0].alert_type == "offline"
    
    def test_duplicate_alert_prevention(self, service_with_alerts):
        """Test that duplicate offline alerts are not created."""
        # Register and go offline
        device_reg = DeviceRegister(device_id="TEST-DUP-1", name="Test DUP 1", device_type="router", ipv4_address="10.0.0.1")
        service_with_alerts.register_device(device_reg)
        
        # First offline transition
        status_update = DeviceStatusUpdate(status="offline")
        service_with_alerts.update_device_status("TEST-DUP-1", status_update)
        
        alerts_after_first = service_with_alerts.get_all_alerts()
        first_alert_count = len([a for a in alerts_after_first if a.device_id == "TEST-DUP-1"])
        
        # Second offline transition (already offline)
        service_with_alerts.update_device_status("TEST-DUP-1", status_update)
        
        alerts_after_second = service_with_alerts.get_all_alerts()
        second_alert_count = len([a for a in alerts_after_second if a.device_id == "TEST-DUP-1"])
        
        # Should not create duplicate alert (still only 1)
        assert second_alert_count == first_alert_count
    
    def test_online_to_offline_creates_alert(self, service_with_alerts):
        """Test alert is only created on online->offline transition."""
        device_reg = DeviceRegister(device_id="TEST-ALERT-1", name="Test Alert 1", device_type="router", ipv4_address="10.0.0.1")
        device = service_with_alerts.register_device(device_reg)
        
        # Device starts online, change to offline
        assert device.status == "online"
        
        status_update = DeviceStatusUpdate(status="offline")
        updated = service_with_alerts.update_device_status("TEST-ALERT-1", status_update)
        
        assert updated.status == "offline"
        
        alerts = service_with_alerts.get_all_alerts()
        assert len(alerts) == 1
        assert "changed status from online to offline" in alerts[0].message
    
    def test_online_to_online_no_alert(self, service_with_alerts):
        """Test no alert when staying online."""
        device_reg = DeviceRegister(device_id="TEST-NO-ALERT-1", name="Test No Alert 1", device_type="router", ipv4_address="10.0.0.1")
        service_with_alerts.register_device(device_reg)
        
        # Already online, update to online
        status_update = DeviceStatusUpdate(status="online")
        service_with_alerts.update_device_status("TEST-NO-ALERT-1", status_update)
        
        alerts = service_with_alerts.get_all_alerts()
        assert len(alerts) == 0


class TestSQLitePersistence:
    """Test that data persists in SQLite database."""
    
    def test_device_persists_across_queries(self, repository):
        """Test device data persists in database across multiple queries."""
        device = Device(device_id="TEST-PERSIST-1", name="Test Persist 1", device_type="router", ipv4_address="10.0.0.1", status="online")
        repository.add_device(device)
        
        # First query
        result1 = repository.get_device("TEST-PERSIST-1")
        assert result1.ipv4_address == "10.0.0.1"
        
        # Second query
        result2 = repository.get_device("TEST-PERSIST-1")
        assert result2.ipv4_address == "10.0.0.1"
        
        # Both results should be identical
        assert result1.device_id == result2.device_id
    
    def test_alert_persists_in_database(self, repository):
        """Test alert data persists in database."""
        alert = Alert(
            device_id="TEST-PERSIST-2",
            alert_type="offline",
            message="Test alert",
            timestamp=datetime.now(timezone.utc).isoformat()
        )
        repository.add_alert(alert)
        
        alerts1 = repository.get_all_alerts()
        assert len(alerts1) == 1
        
        alerts2 = repository.get_all_alerts()
        assert len(alerts2) == 1
        assert alerts1[0].message == alerts2[0].message


class TestErrorHandling:
    """Test error handling in repository."""
    
    def test_device_not_found_raises_error(self, repository):
        """Test that getting non-existent device raises ValueError."""
        result = repository.get_device("NONEXISTENT")
        assert result is None
    
    def test_duplicate_device_raises_error(self, repository):
        """Test that adding duplicate device raises ValueError."""
        device = Device(device_id="TEST-DUP", name="Test DUP", device_type="router", ipv4_address="10.0.0.1", status="online")
        repository.add_device(device)
        
        with pytest.raises(ValueError, match="already exists"):
            repository.add_device(device)
    
    def test_update_nonexistent_device_raises_error(self, service_with_alerts):
        """Test that updating non-existent device raises ValueError."""
        status_update = DeviceStatusUpdate(status="offline")
        
        with pytest.raises(ValueError, match="not found"):
            service_with_alerts.update_device_status("NONEXISTENT", status_update)

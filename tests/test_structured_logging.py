"""Tests for structured logging, request tracing, and redaction."""

import json
import pytest
import structlog
import tempfile
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient

from app.main import app
from app.database import Base, get_db
from app.logging_config import RedactionProcessor


@pytest.fixture
def test_db_file():
    """Create a temporary database file for testing."""
    # Create a temporary file
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    
    yield path
    
    # Clean up
    if os.path.exists(path):
        os.unlink(path)


@pytest.fixture
def test_db_session(test_db_file):
    """Create an isolated SQLite database for testing."""
    database_url = f"sqlite:///{test_db_file}"
    engine = create_engine(
        database_url, 
        echo=False,
        connect_args={"check_same_thread": False}
    )
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    
    yield session
    
    session.close()
    engine.dispose()


@pytest.fixture
def test_client(test_db_session):
    """Create a TestClient with dependency override for database."""
    from app.database import get_db
    
    def override_get_db():
        """Return test database session for all requests."""
        yield test_db_session
    
    app.dependency_overrides[get_db] = override_get_db
    
    try:
        yield TestClient(app)
    finally:
        # Clean up dependency overrides
        app.dependency_overrides.clear()


class TestRequestIDMiddleware:
    """Test request ID generation, validation, and propagation."""
    
    def test_generated_request_id_on_missing_header(self, test_client, capsys):
        """Test that a request ID is generated when not provided."""
        response = test_client.get("/health")
        
        assert response.status_code == 200
        assert "X-Request-ID" in response.headers
        request_id = response.headers["X-Request-ID"]
        
        # Request ID should be a valid UUID hex (32 chars)
        assert len(request_id) == 32
        assert all(c in "0123456789abcdef" for c in request_id)
    
    def test_supplied_valid_request_id_returned(self, test_client, capsys):
        """Test that a valid supplied request ID is returned in response."""
        test_id = "lab-trace-101"
        response = test_client.get("/health", headers={"X-Request-ID": test_id})
        
        assert response.status_code == 200
        assert response.headers["X-Request-ID"] == test_id
    
    def test_invalid_request_id_rejected_generates_new(self, test_client, capsys):
        """Test that invalid request IDs are rejected and new ones generated."""
        # Invalid: contains special characters beyond alphanumeric, underscore, hyphen
        invalid_id = "lab-trace-101@invalid"
        response = test_client.get("/health", headers={"X-Request-ID": invalid_id})
        
        assert response.status_code == 200
        returned_id = response.headers["X-Request-ID"]
        
        # Should NOT be the invalid ID
        assert returned_id != invalid_id
        # Should be a generated UUID
        assert len(returned_id) == 32


class TestStructuredLogging:
    """Test that structured logging events are created correctly."""
    
    def test_device_registration_creates_json_events(self, test_client, caplog):
        """Test that device registration creates structured JSON logs."""
        response = test_client.post(
            "/devices",
            json={
                "device_id": "TEST-REG-1",
                "device_type": "router",
                "ipv4_address": "10.0.0.1"
            }
        )
        
        assert response.status_code == 201
        
        # caplog captures from the logging module
        log_records = caplog.records
        
        # Filter for JSON-structured logs (look for event in record)
        json_logs = [r for r in log_records if hasattr(r, 'msg') and isinstance(r.msg, str)]
        
        # Should have multiple log records
        assert len(json_logs) > 0
        
        # Check for expected events
        events = [r.getMessage() for r in json_logs]
        
        # At minimum should have device_registered or request_completed
        assert any("device_registr" in msg or "request_complet" in msg for msg in events)
    
    def test_device_not_found_creates_warning_event(self, test_client, caplog):
        """Test that accessing non-existent device creates WARNING event."""
        response = test_client.get("/devices/NONEXISTENT-999")
        
        assert response.status_code == 404
        
        # caplog captures from the logging module
        log_records = caplog.records
        
        # Should have warning level logs
        warning_logs = [r for r in log_records if r.levelno >= 30]  # WARNING level and above
        assert len(warning_logs) > 0


class TestRequestIDCorrelation:
    """Test that events within a request share the same request ID."""
    
    def test_device_status_change_events_share_request_id(self, test_client, caplog):
        """Test that device status change and alert are correlated by request ID."""
        test_id = "lab-trace-201"
        
        # First, register a device
        response = test_client.post(
            "/devices",
            json={
                "device_id": "TEST-TRACE-1",
                "device_type": "router",
                "ipv4_address": "10.0.0.1"
            },
            headers={"X-Request-ID": test_id}
        )
        assert response.status_code == 201
        
        # Clear logs from previous request
        caplog.clear()
        
        # Now update status to offline (should trigger alert)
        response = test_client.patch(
            "/devices/TEST-TRACE-1/status",
            json={"status": "offline"},
            headers={"X-Request-ID": test_id}
        )
        assert response.status_code == 200
        
        # Check response header has request ID
        assert response.headers.get("X-Request-ID") == test_id
        
        # Analyze logs - structlog adds request_id to context
        log_records = caplog.records
        
        # Look for logs that contain our test_id
        # Note: structlog binds context variables to records
        matching_logs = []
        for record in log_records:
            msg = record.getMessage()
            if test_id in msg:
                matching_logs.append(msg)
        
        # Should have multiple events with our request ID
        assert len(matching_logs) >= 2


class TestRedaction:
    """Test that sensitive fields are properly masked in logs."""
    
    def test_sensitive_fields_redacted(self):
        """Test that sensitive field values are masked."""
        redactor = RedactionProcessor()
        
        # Create a dict with sensitive fields
        event_dict = {
            "event": "test_event",
            "device_id": "RTR-TEST",
            "password": "DEMO-DO-NOT-USE",
            "token": "SECRET-TOKEN",
            "hashed_password": "$argon2id$secret-hash",
            "access_token": "SECRET-ACCESS-TOKEN",
            "normal_field": "should_remain"
        }
        
        # Apply redaction
        result = redactor(None, None, event_dict)
        
        # Sensitive fields should be masked
        assert result["password"] == "***"
        assert result["token"] == "***"
        assert result["hashed_password"] == "***"
        assert result["access_token"] == "***"
        
        # Normal fields should remain
        assert result["device_id"] == "RTR-TEST"
        assert result["normal_field"] == "should_remain"
    
    def test_case_insensitive_redaction(self):
        """Test that field name matching is case-insensitive."""
        redactor = RedactionProcessor()
        
        event_dict = {
            "event": "test",
            "PASSWORD": "secret1",
            "Token": "secret2",
            "API_KEY": "secret3"
        }
        
        result = redactor(None, None, event_dict)
        
        # All should be redacted despite case differences
        assert result["PASSWORD"] == "***"
        assert result["Token"] == "***"
        assert result["API_KEY"] == "***"


class TestPersistenceWithLogging:
    """Test that logging doesn't interfere with database persistence."""
    
    def test_device_persists_after_logging(self, test_client):
        """Test that devices persist correctly even with logging."""
        # Register device
        response = test_client.post(
            "/devices",
            json={
                "device_id": "TEST-PERSIST-1",
                "device_type": "switch",
                "ipv4_address": "10.0.0.2"
            }
        )
        assert response.status_code == 201
        
        # Retrieve device
        response = test_client.get("/devices/TEST-PERSIST-1")
        assert response.status_code == 200
        assert response.json()["device_id"] == "TEST-PERSIST-1"
        
        # Update status
        response = test_client.patch(
            "/devices/TEST-PERSIST-1/status",
            json={"status": "offline"}
        )
        assert response.status_code == 200
        assert response.json()["status"] == "offline"
        
        # Verify status persisted
        response = test_client.get("/devices/TEST-PERSIST-1")
        assert response.status_code == 200
        assert response.json()["status"] == "offline"
    
    def test_alert_created_on_offline_transition(self, test_client):
        """Test that alerts are created correctly with logging enabled."""
        # Register device
        test_client.post(
            "/devices",
            json={
                "device_id": "TEST-ALERT-1",
                "device_type": "server",
                "ipv4_address": "10.0.0.3"
            }
        )
        
        # Update to offline (should create alert)
        test_client.patch(
            "/devices/TEST-ALERT-1/status",
            json={"status": "offline"}
        )
        
        # Get alerts
        response = test_client.get("/alerts")
        assert response.status_code == 200
        alerts = response.json()
        
        # Should have one alert for this device
        device_alerts = [a for a in alerts if a["device_id"] == "TEST-ALERT-1"]
        assert len(device_alerts) == 1
        assert device_alerts[0]["alert_type"] == "offline"
        
        # Update to offline again (should NOT create duplicate alert)
        test_client.patch(
            "/devices/TEST-ALERT-1/status",
            json={"status": "offline"}
        )
        
        # Get alerts again
        response = test_client.get("/alerts")
        alerts = response.json()
        
        # Still only one alert
        device_alerts = [a for a in alerts if a["device_id"] == "TEST-ALERT-1"]
        assert len(device_alerts) == 1

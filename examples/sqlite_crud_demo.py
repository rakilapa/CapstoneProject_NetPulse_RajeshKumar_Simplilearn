"""SQLite CRUD demonstration for NetPulse database integration."""

import os
from datetime import datetime, timezone
from app.database import SessionLocal, init_db, engine, Base
from app.database import DeviceORM, AlertORM
from app.models import Device, DeviceRegister, DeviceStatusUpdate, Alert
from app.service import DeviceService
from app.sql_repository import SQLAlchemyDeviceRepository


def demo_crud():
    """Demonstrate CRUD operations with SQLite persistence."""
    
    print("=" * 70)
    print("NetPulse SQLite CRUD Demonstration")
    print("=" * 70)
    
    # Initialize database
    print("\n1. Initialize database...")
    init_db()
    print("   ✓ Database initialized")
    
    # Get a session
    db = SessionLocal()
    repository = SQLAlchemyDeviceRepository(db)
    
    # Define alert callback
    def on_offline_alert(device_id: str):
        """Callback triggered when device goes offline."""
        message = f"Device {device_id} changed status from online to offline"
        alert = Alert(
            device_id=device_id,
            alert_type="offline",
            message=message,
            timestamp=datetime.now(timezone.utc).isoformat()
        )
        repository.add_alert(alert)
    
    service = DeviceService(repository, on_offline_alert=on_offline_alert)
    
    # CREATE - Add devices
    print("\n2. CREATE - Register devices...")
    device1 = DeviceRegister(device_id="DEMO-RTR-1", device_type="router", ipv4_address="10.0.0.1")
    device2 = DeviceRegister(device_id="DEMO-SWI-1", device_type="switch", ipv4_address="10.0.0.2")
    
    result1 = service.register_device(device1)
    result2 = service.register_device(device2)
    print(f"   ✓ Created: {result1.device_id} ({result1.device_type})")
    print(f"   ✓ Created: {result2.device_id} ({result2.device_type})")
    
    # READ - Get devices
    print("\n3. READ - Retrieve devices...")
    all_devices = service.get_all_devices()
    print(f"   ✓ Total devices in database: {len(all_devices)}")
    for dev in all_devices:
        if dev.device_id.startswith("DEMO"):
            print(f"     - {dev.device_id}: {dev.device_type} at {dev.ipv4_address} ({dev.status})")
    
    # UPDATE - Change device status
    print("\n4. UPDATE - Change device status (triggers alert)...")
    status_update = DeviceStatusUpdate(status="offline")
    updated = service.update_device_status("DEMO-RTR-1", status_update)
    print(f"   ✓ Updated: {updated.device_id} status to {updated.status}")
    
    alerts = service.get_all_alerts()
    demo_alerts = [a for a in alerts if a.device_id.startswith("DEMO")]
    print(f"   ✓ Alerts created: {len(demo_alerts)}")
    if demo_alerts:
        print(f"     - {demo_alerts[0].message}")
    
    # Demonstrate transaction behavior
    print("\n5. TRANSACTION DEMO - Atomicity of status + alert...")
    print("   Attempting to update DEMO-SWI-1 to offline...")
    try:
        status_update = DeviceStatusUpdate(status="offline")
        service.update_device_status("DEMO-SWI-1", status_update)
        print("   ✓ Transaction committed successfully")
        alerts = service.get_all_alerts()
        demo_alerts = [a for a in alerts if a.device_id.startswith("DEMO")]
        print(f"   ✓ Total DEMO alerts now: {len(demo_alerts)}")
    except Exception as e:
        print(f"   ✗ Transaction rolled back due to: {e}")
    
    # DELETE - Clean up demo data
    print("\n6. DELETE - Remove demo devices...")
    db.query(DeviceORM).filter(DeviceORM.device_id.startswith("DEMO")).delete()
    db.query(AlertORM).filter(AlertORM.device_id.startswith("DEMO")).delete()
    db.commit()
    print("   ✓ Demo data cleaned up")
    
    # Verify cleanup
    all_devices = service.get_all_devices()
    demo_count = len([d for d in all_devices if d.device_id.startswith("DEMO")])
    print(f"   ✓ Remaining DEMO devices: {demo_count}")
    
    db.close()
    
    print("\n" + "=" * 70)
    print("✅ CRUD demonstration completed!")
    print("=" * 70)
    print("\nKey learnings:")
    print("- CREATE: Devices persist in SQLite even after app restart")
    print("- READ: Query existing devices from database")
    print("- UPDATE: Status changes trigger alerts atomically")
    print("- DELETE: Clean up data while maintaining referential integrity")
    print("- TRANSACTION: Device status and alert saved together or not at all")


if __name__ == "__main__":
    demo_crud()

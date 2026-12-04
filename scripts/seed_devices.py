#!/usr/bin/env python3
"""
Seed script for NetPulse demo devices.

Creates 15 demo network devices in the SQLite database if they don't already exist.
Idempotent: safe to run multiple times; skips existing demo records.
"""

import sys
import os

# Add parent directory to path so we can import app
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy.orm import Session
from app.database import SessionLocal, DeviceORM, init_db
from datetime import datetime, timezone


# Demo dataset: 15 devices
DEMO_DEVICES = [
    {"device_id": "CISCO-CORE-01", "name": "Cisco-Core-Router-01", "device_type": "router", "ipv4_address": "192.168.60.11", "status": "online"},
    {"device_id": "BRANCH-RTR-02", "name": "Branch-Router-02", "device_type": "router", "ipv4_address": "192.168.60.12", "status": "offline"},
    {"device_id": "OFFICE-RTR-03", "name": "Office-Router-03", "device_type": "router", "ipv4_address": "192.168.60.13", "status": "online"},
    {"device_id": "EDGE-RTR-04", "name": "Edge-Router-04", "device_type": "router", "ipv4_address": "192.168.60.14", "status": "online"},
    {"device_id": "LAB-RTR-05", "name": "Lab-Router-05", "device_type": "router", "ipv4_address": "192.168.60.15", "status": "offline"},
    {"device_id": "CISCO-SW-01", "name": "Cisco-Edge-Switch-01", "device_type": "switch", "ipv4_address": "10.20.60.21", "status": "online"},
    {"device_id": "FLOOR-SW-02", "name": "Floor-Switch-02", "device_type": "switch", "ipv4_address": "10.20.60.22", "status": "online"},
    {"device_id": "BRANCH-SW-03", "name": "Branch-Switch-03", "device_type": "switch", "ipv4_address": "10.20.60.23", "status": "offline"},
    {"device_id": "LAB-SW-04", "name": "Lab-Switch-04", "device_type": "switch", "ipv4_address": "10.20.60.24", "status": "online"},
    {"device_id": "ACCESS-SW-05", "name": "Access-Switch-05", "device_type": "switch", "ipv4_address": "10.20.60.25", "status": "online"},
    {"device_id": "APP-SRV-01", "name": "App-Server-01", "device_type": "server", "ipv4_address": "172.16.60.31", "status": "online"},
    {"device_id": "DB-SRV-02", "name": "Database-Server-02", "device_type": "server", "ipv4_address": "172.16.60.32", "status": "online"},
    {"device_id": "BACKUP-SRV-03", "name": "Backup-Server-03", "device_type": "server", "ipv4_address": "172.16.60.33", "status": "offline"},
    {"device_id": "FILE-SRV-04", "name": "File-Server-04", "device_type": "server", "ipv4_address": "172.16.60.34", "status": "online"},
    {"device_id": "MONITOR-SRV-05", "name": "Monitoring-Server-05", "device_type": "server", "ipv4_address": "172.16.60.35", "status": "online"},
]


def seed_devices():
    """
    Seed the database with demo devices.
    
    Idempotent: identifies existing demo records by device name and skips them.
    Reports inserted and skipped counts.
    """
    # Initialize database tables
    init_db()
    
    # Open session
    db: Session = SessionLocal()
    
    try:
        inserted = 0
        skipped = 0
        
        for device_data in DEMO_DEVICES:
            # Check if device already exists by device_id or name
            existing = db.query(DeviceORM).filter(
                (DeviceORM.device_id == device_data["device_id"]) |
                (DeviceORM.name == device_data["name"])
            ).first()
            
            if existing:
                skipped += 1
                print(f"  SKIP: {device_data['name']} (already exists)")
                continue
            
            # Create new device
            db_device = DeviceORM(
                device_id=device_data["device_id"],
                name=device_data["name"],
                device_type=device_data["device_type"],
                ipv4_address=device_data["ipv4_address"],
                status=device_data["status"],
                created_at=datetime.now(timezone.utc),
                updated_at=datetime.now(timezone.utc)
            )
            db.add(db_device)
            inserted += 1
            print(f"  INSERT: {device_data['name']} ({device_data['status']})")
        
        # Commit all inserts
        db.commit()
        
        # Report results
        print(f"\nSeed complete: {inserted} inserted, {skipped} skipped")
        return inserted, skipped
        
    except Exception as e:
        db.rollback()
        print(f"Error during seeding: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    print("Seeding NetPulse demo devices...")
    inserted, skipped = seed_devices()
    sys.exit(0 if inserted >= 0 else 1)

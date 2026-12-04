#!/usr/bin/env python3
"""Seed or remove only the explicitly marked Capstone 7 demo alerts."""

import argparse
from datetime import datetime, timedelta, timezone

from sqlalchemy import inspect
from sqlalchemy.orm import Session

from app.database import AlertORM, DeviceORM, SessionLocal


DEMO_ALERTS = (
    (
        "DEMO-HO7-A001",
        "BRANCH-RTR-02",
        "offline",
        "[DEMO-HO7] Branch router reported unreachable during the analytics lab.",
    ),
    (
        "DEMO-HO7-A002",
        "BRANCH-RTR-02",
        "offline",
        "[DEMO-HO7] Follow-up check confirmed the branch router remains offline.",
    ),
    (
        "DEMO-HO7-A003",
        "BACKUP-SRV-03",
        "offline",
        "[DEMO-HO7] Backup server is unavailable during the analytics lab.",
    ),
    (
        "DEMO-HO7-A004",
        "BRANCH-SW-03",
        "offline",
        "[DEMO-HO7] Branch access switch is unavailable during the analytics lab.",
    ),
)
DEMO_ALERT_IDS = tuple(alert[0] for alert in DEMO_ALERTS)
DEMO_MESSAGE_PREFIX = "[DEMO-HO7]"


def _validate_schema(session: Session) -> None:
    inspector = inspect(session.get_bind())
    if not inspector.has_table("alerts"):
        raise RuntimeError("The SQLite database has no alerts table; no data was changed.")
    alert_columns = {column["name"] for column in inspector.get_columns("alerts")}
    device_columns = {column["name"] for column in inspector.get_columns("devices")}
    required_alert_columns = {"id", "device_id", "alert_type", "message", "timestamp"}
    if not required_alert_columns.issubset(alert_columns) or not {
        "device_id",
        "name",
    }.issubset(device_columns):
        raise RuntimeError("The existing SQLite schema does not support demo alerts.")


def seed_demo_alerts() -> tuple[int, int]:
    """Insert missing marked demo alerts; return inserted and skipped counts."""
    db: Session = SessionLocal()
    try:
        _validate_schema(db)
        expected_device_ids = {alert[1] for alert in DEMO_ALERTS}
        existing_device_ids = {
            row[0]
            for row in db.query(DeviceORM.device_id)
            .filter(DeviceORM.device_id.in_(expected_device_ids))
            .all()
        }
        missing_device_ids = expected_device_ids - existing_device_ids
        if missing_device_ids:
            missing = ", ".join(sorted(missing_device_ids))
            raise RuntimeError(
                f"Required demo devices are missing: {missing}; no alerts were added."
            )

        existing_rows = {
            row.id: row
            for row in db.query(AlertORM)
            .filter(AlertORM.id.in_(DEMO_ALERT_IDS))
            .all()
        }
        for alert_id, row in existing_rows.items():
            if not row.message.startswith(DEMO_MESSAGE_PREFIX):
                raise RuntimeError(
                    f"Alert ID {alert_id} is already used by a non-demo alert."
                )

        now = datetime.now(timezone.utc)
        inserted = 0
        skipped = 0
        for index, (alert_id, device_id, alert_type, message) in enumerate(DEMO_ALERTS):
            if alert_id in existing_rows:
                skipped += 1
                continue
            db.add(
                AlertORM(
                    id=alert_id,
                    device_id=device_id,
                    alert_type=alert_type,
                    message=message,
                    timestamp=(now + timedelta(seconds=index)).isoformat(),
                )
            )
            inserted += 1

        db.commit()
        print(f"Demo alert seed complete: {inserted} inserted, {skipped} skipped")
        return inserted, skipped
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def cleanup_demo_alerts() -> int:
    """Delete only marked alerts whose IDs belong to this demo seed."""
    db: Session = SessionLocal()
    try:
        _validate_schema(db)
        deleted = (
            db.query(AlertORM)
            .filter(
                AlertORM.id.in_(DEMO_ALERT_IDS),
                AlertORM.message.like(f"{DEMO_MESSAGE_PREFIX}%"),
            )
            .delete(synchronize_session=False)
        )
        db.commit()
        print(f"Demo alert cleanup complete: {deleted} deleted")
        return deleted
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--cleanup",
        action="store_true",
        help="remove only the four marked Capstone 7 demo alerts",
    )
    args = parser.parse_args()
    if args.cleanup:
        cleanup_demo_alerts()
    else:
        seed_demo_alerts()


if __name__ == "__main__":
    main()

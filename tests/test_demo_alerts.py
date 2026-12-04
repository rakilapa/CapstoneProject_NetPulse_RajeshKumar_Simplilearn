"""Tests for safe, repeatable and reversible Capstone 7 alert seeding."""

import pytest
from sqlalchemy import create_engine, func, inspect
from sqlalchemy.orm import sessionmaker

from app.database import AlertORM, Base, DeviceORM
from scripts import seed_demo_alerts


@pytest.fixture
def demo_session_factory(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path / 'demo-alerts.db'}")
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine)
    with session_factory() as session:
        session.add_all(
            [
                DeviceORM(
                    device_id=device_id,
                    name=name,
                    device_type=device_type,
                    ipv4_address=ip_address,
                    status="offline",
                )
                for device_id, name, device_type, ip_address in (
                    ("BRANCH-RTR-02", "Branch-Router-02", "router", "192.168.60.12"),
                    ("BACKUP-SRV-03", "Backup-Server-03", "server", "172.16.60.33"),
                    ("BRANCH-SW-03", "Branch-Switch-03", "switch", "10.20.60.23"),
                )
            ]
        )
        session.add(
            AlertORM(
                id="EXISTING-ALERT-1",
                device_id="BRANCH-RTR-02",
                alert_type="offline",
                message="Existing alert must be preserved",
                timestamp="2025-01-01T00:00:00+00:00",
            )
        )
        session.commit()

    monkeypatch.setattr(seed_demo_alerts, "SessionLocal", session_factory)
    yield session_factory
    engine.dispose()


def test_demo_seed_is_idempotent_and_cleanup_is_limited(demo_session_factory):
    assert seed_demo_alerts.seed_demo_alerts() == (4, 0)
    assert seed_demo_alerts.seed_demo_alerts() == (0, 4)

    with demo_session_factory() as session:
        seeded_alerts = (
            session.query(AlertORM)
            .filter(AlertORM.id.in_(seed_demo_alerts.DEMO_ALERT_IDS))
            .all()
        )
        assert len(seeded_alerts) == 4
        repeated_devices = (
            session.query(AlertORM.device_id)
            .filter(AlertORM.id.in_(seed_demo_alerts.DEMO_ALERT_IDS))
            .group_by(AlertORM.device_id)
            .having(func.count(AlertORM.id) > 1)
            .all()
        )
        assert repeated_devices == [("BRANCH-RTR-02",)]

    assert seed_demo_alerts.cleanup_demo_alerts() == 4
    assert seed_demo_alerts.cleanup_demo_alerts() == 0

    with demo_session_factory() as session:
        assert session.query(AlertORM).count() == 1
        assert session.query(AlertORM).one().message == "Existing alert must be preserved"
        assert session.query(DeviceORM).count() == 3


def test_seed_refuses_missing_devices_without_inserting_alerts(demo_session_factory):
    with demo_session_factory() as session:
        session.query(DeviceORM).filter(
            DeviceORM.device_id == "BRANCH-SW-03"
        ).delete()
        session.commit()

    with pytest.raises(RuntimeError, match="Required demo devices are missing"):
        seed_demo_alerts.seed_demo_alerts()

    with demo_session_factory() as session:
        assert session.query(AlertORM).count() == 1


def test_seed_refuses_missing_alert_schema_without_creating_tables(demo_session_factory):
    with demo_session_factory() as session:
        engine = session.get_bind()
    with engine.begin() as connection:
        connection.exec_driver_sql("DROP TABLE alerts")

    with pytest.raises(RuntimeError, match="no alerts table"):
        seed_demo_alerts.seed_demo_alerts()

    assert not inspect(engine).has_table("alerts")

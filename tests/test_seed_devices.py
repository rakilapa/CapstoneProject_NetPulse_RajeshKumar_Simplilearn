"""Tests for repeatable seeding of the Capstone 5 demo dataset."""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base, DeviceORM
from app.sql_repository import SQLAlchemyDeviceRepository
from app.models import Device
from scripts import seed_devices


@pytest.fixture
def seed_session_factory(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path / 'seed.db'}")
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine)
    monkeypatch.setattr(seed_devices, "init_db", lambda: None)
    monkeypatch.setattr(seed_devices, "SessionLocal", session_factory)
    yield session_factory
    engine.dispose()


def test_seed_is_idempotent_and_preserves_existing_records(seed_session_factory, capsys):
    with seed_session_factory() as session:
        SQLAlchemyDeviceRepository(session).add_device(
            Device(
                device_id="EXISTING-UUID-123",
                name="Existing device",
                device_type="server",
                ipv4_address="198.51.100.10",
                status="online",
            )
        )

    assert seed_devices.seed_devices() == (15, 0)
    assert seed_devices.seed_devices() == (0, 15)
    assert "Seed complete: 15 inserted, 0 skipped" in capsys.readouterr().out

    with seed_session_factory() as session:
        devices = session.query(DeviceORM).all()

    assert len(devices) == 16
    existing = next(device for device in devices if device.device_id == "EXISTING-UUID-123")
    assert existing.name == "Existing device"
    assert existing.ipv4_address == "198.51.100.10"

"""Tests for device-list filters, pagination, and backwards-compatible names."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app import database
from app.database import Base, get_db
from app.main import app
from app.models import Device
from app.sql_repository import SQLAlchemyDeviceRepository


@pytest.fixture
def test_client(tmp_path):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'devices.db'}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine)

    def override_get_db():
        with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    with session_factory() as session:
        repository = SQLAlchemyDeviceRepository(session)
        for index in range(22):
            repository.add_device(
                Device(
                    device_id=f"DEVICE-{index:02}",
                    name="Cisco Core" if index == 0 else f"Device {index:02}",
                    device_type="router" if index % 2 == 0 else "switch",
                    ipv4_address=f"10.0.{index // 255}.{index % 255 + 1}",
                    status="offline" if index % 3 == 0 else "online",
                )
            )

    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_unfiltered_list_returns_all_records_in_id_order(test_client):
    response = test_client.get("/devices")

    assert response.status_code == 200
    devices = response.json()
    assert len(devices) == 22
    assert [device["device_id"] for device in devices] == sorted(
        device["device_id"] for device in devices
    )


def test_status_device_type_and_search_filters(test_client):
    offline = test_client.get("/devices?status=offline")
    routers = test_client.get("/devices?device_type=router")
    search = test_client.get("/devices?search=cIsCo")
    combined = test_client.get(
        "/devices?search=Cisco&status=offline&device_type=router"
    )
    no_matches = test_client.get("/devices?search=NoSuchDevice")

    assert all(
        response.status_code == 200
        for response in (offline, routers, search, combined, no_matches)
    )
    assert all(device["status"] == "offline" for device in offline.json())
    assert all(device["device_type"] == "router" for device in routers.json())
    assert [device["name"] for device in search.json()] == ["Cisco Core"]
    assert [device["device_id"] for device in combined.json()] == ["DEVICE-00"]
    assert no_matches.json() == []


def test_pagination_applies_offset_before_limit(test_client):
    response = test_client.get("/devices?limit=5&offset=5")

    assert response.status_code == 200
    assert [device["device_id"] for device in response.json()] == [
        f"DEVICE-{index:02}" for index in range(5, 10)
    ]


def test_offset_without_limit_uses_default_page_size(test_client):
    response = test_client.get("/devices?offset=1")

    assert response.status_code == 200
    assert len(response.json()) == 20
    assert response.json()[0]["device_id"] == "DEVICE-01"


@pytest.mark.parametrize("query", ["limit=0", "limit=101", "offset=-1"])
def test_invalid_pagination_returns_422(test_client, query):
    response = test_client.get(f"/devices?{query}")

    assert response.status_code == 422


def test_registration_without_name_defaults_to_device_id(test_client):
    response = test_client.post(
        "/devices",
        json={
            "device_id": "DEVICE-NO-NAME",
            "device_type": "server",
            "ipv4_address": "192.0.2.10",
        },
    )

    assert response.status_code == 201
    assert response.json()["name"] == "DEVICE-NO-NAME"


def test_database_initialization_adds_name_to_existing_schema(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path / 'legacy.db'}")
    with engine.begin() as connection:
        connection.execute(
            text(
                "CREATE TABLE devices ("
                "device_id VARCHAR(50) PRIMARY KEY, "
                "device_type VARCHAR(20) NOT NULL, "
                "ipv4_address VARCHAR(15) NOT NULL, "
                "status VARCHAR(20) NOT NULL, "
                "created_at DATETIME NOT NULL, "
                "updated_at DATETIME NOT NULL)"
            )
        )
        connection.execute(
            text(
                "INSERT INTO devices "
                "(device_id, device_type, ipv4_address, status, created_at, updated_at) "
                "VALUES ('EXISTING-UUID', 'server', '192.0.2.20', 'online', "
                "'2026-01-01', '2026-01-01')"
            )
        )
    monkeypatch.setattr(database, "engine", engine)

    database.init_db()

    with engine.connect() as connection:
        name = connection.execute(
            text("SELECT name FROM devices WHERE device_id = 'EXISTING-UUID'")
        ).scalar_one()
    engine.dispose()

    assert name == "EXISTING-UUID"

"""Isolated tests for read-only device and alert analytics."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import sessionmaker

from app.database import AlertORM, Base, DeviceORM, get_db
from app.main import app
from app.models import Alert, Device
from app.sql_repository import SQLAlchemyDeviceRepository


@pytest.fixture
def analytics_context(tmp_path):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'analytics.db'}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine)

    def override_get_db():
        with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        yield TestClient(app), session_factory, engine
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def add_device(repository, device_id, name, device_type, status):
    return repository.add_device(
        Device(
            device_id=device_id,
            name=name,
            device_type=device_type,
            ipv4_address="192.0.2.10",
            status=status,
        )
    )


def add_alert(repository, device_id, suffix, timestamp):
    return repository.add_alert(
        Alert(
            device_id=device_id,
            alert_type="offline",
            message=f"Alert {suffix}",
            timestamp=timestamp,
        )
    )


def test_analytics_groups_counts_joins_and_orders_latest_alerts(analytics_context):
    client, session_factory, _ = analytics_context
    with session_factory() as session:
        repository = SQLAlchemyDeviceRepository(session)
        add_device(repository, "RTR-1", "Core router", "router", "online")
        add_device(repository, "RTR-2", "Branch router", "router", "offline")
        add_device(repository, "SRV-1", "App server", "server", "online")
        add_alert(repository, "RTR-1", "1", "2026-01-01T10:00:00+00:00")
        add_alert(repository, "RTR-1", "2", "2026-01-03T10:00:00+00:00")
        add_alert(repository, "RTR-2", "3", "2026-01-02T10:00:00+00:00")

    response = client.get("/analytics/devices")

    assert response.status_code == 200
    data = response.json()
    assert data["summary"] == {
        "total_devices": 3,
        "online_devices": 2,
        "offline_devices": 1,
        "total_alerts": 3,
        "repeated_alert_device_count": 1,
    }
    assert {
        item["device_type"]: item
        for item in data["devices_by_type"]
    } == {
        "router": {
            "device_type": "router",
            "total_devices": 2,
            "online_count": 1,
            "offline_count": 1,
        },
        "server": {
            "device_type": "server",
            "total_devices": 1,
            "online_count": 1,
            "offline_count": 0,
        },
        "switch": {
            "device_type": "switch",
            "total_devices": 0,
            "online_count": 0,
            "offline_count": 0,
        },
    }
    counts = {row["device_id"]: row for row in data["alert_counts_by_device"]}
    assert counts["SRV-1"]["alert_count"] == 0
    assert counts["SRV-1"]["latest_alert_at"] is None
    assert data["repeated_alert_devices"] == [
        {
            "device_id": "RTR-1",
            "device_name": "Core router",
            "alert_count": 2,
            "latest_alert_at": "2026-01-03T10:00:00+00:00",
        }
    ]
    assert [alert["message"] for alert in data["latest_alerts"]] == [
        "Alert 2",
        "Alert 3",
        "Alert 1",
    ]


def test_empty_database_returns_zero_totals_and_empty_alert_lists(analytics_context):
    client, _, _ = analytics_context

    response = client.get("/analytics/devices")

    assert response.status_code == 200
    data = response.json()
    assert data["summary"] == {
        "total_devices": 0,
        "online_devices": 0,
        "offline_devices": 0,
        "total_alerts": 0,
        "repeated_alert_device_count": 0,
    }
    assert data["devices_by_type"] == [
        {"device_type": "router", "total_devices": 0, "online_count": 0, "offline_count": 0},
        {"device_type": "server", "total_devices": 0, "online_count": 0, "offline_count": 0},
        {"device_type": "switch", "total_devices": 0, "online_count": 0, "offline_count": 0},
    ]
    assert data["alert_counts_by_device"] == []
    assert data["repeated_alert_devices"] == []
    assert data["latest_alerts"] == []


def test_analytics_endpoint_does_not_change_device_or_alert_records(analytics_context):
    client, session_factory, _ = analytics_context
    with session_factory() as session:
        repository = SQLAlchemyDeviceRepository(session)
        add_device(repository, "RTR-1", "Core router", "router", "online")
        add_alert(repository, "RTR-1", "1", "2026-01-01T10:00:00+00:00")
        before = (
            session.query(DeviceORM.device_id, DeviceORM.name, DeviceORM.status).all(),
            session.query(AlertORM.id, AlertORM.device_id, AlertORM.message).all(),
        )

    assert client.get("/analytics/devices").status_code == 200

    with session_factory() as session:
        after = (
            session.query(DeviceORM.device_id, DeviceORM.name, DeviceORM.status).all(),
            session.query(AlertORM.id, AlertORM.device_id, AlertORM.message).all(),
        )
    assert after == before


def test_analytics_indexes_are_created_for_existing_schema(analytics_context, monkeypatch):
    _, _, engine = analytics_context
    from app import database

    with engine.begin() as connection:
        connection.execute(text("DROP INDEX ix_alerts_latest"))
    monkeypatch.setattr(database, "engine", engine)

    database.init_db()

    index_names = {index["name"] for index in inspect(engine).get_indexes("alerts")}
    assert "ix_alerts_latest" in index_names

    with engine.connect() as connection:
        plan = connection.execute(
            text(
                "EXPLAIN QUERY PLAN "
                "SELECT id, device_id, timestamp FROM ("
                "SELECT id, device_id, timestamp, "
                "ROW_NUMBER() OVER (ORDER BY timestamp DESC, created_at DESC, id DESC) "
                "AS alert_rank FROM alerts)"
            )
        ).all()
    assert any("ix_alerts_latest" in row[3] for row in plan)

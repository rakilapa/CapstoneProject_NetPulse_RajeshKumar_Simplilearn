from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from app.config import JWT_ALGORITHM, JWT_SECRET_KEY
from app.database import Base, DeviceORM, UserORM, get_db
from app.main import app
from app.security import hash_password
from scripts.seed_users import seed_users

pytestmark = pytest.mark.real_auth


@pytest.fixture
def auth_context(tmp_path):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'auth.db'}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)

    def override_get_db():
        with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        yield TestClient(app), session_factory
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def add_user(
    session_factory,
    username="admin",
    password="correct-horse-battery-9",
    role="admin",
    active=True,
    stored_hash=None,
):
    with session_factory() as session:
        user = UserORM(
            username=username,
            hashed_password=stored_hash or hash_password(password),
            role=role,
            is_active=active,
        )
        session.add(user)
        session.commit()
        session.refresh(user)
        return user.id


def login(client, username="admin", password="correct-horse-battery-9"):
    return client.post("/auth/login", json={"username": username, "password": password})


def authorization(token):
    return {"Authorization": f"Bearer {token}"}


def signed_token(username, **claims):
    now = datetime.now(timezone.utc)
    payload = {"sub": username, "iat": now, "exp": now + timedelta(minutes=5)}
    payload.update(claims)
    return jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)


def test_login_returns_short_lived_token_and_safe_profile(auth_context):
    client, session_factory = auth_context
    user_id = add_user(session_factory)

    response = login(client)

    assert response.status_code == 200
    token_data = response.json()
    assert token_data["token_type"] == "bearer"
    assert token_data["expires_in"] == 1800
    claims = jwt.decode(
        token_data["access_token"],
        JWT_SECRET_KEY,
        algorithms=[JWT_ALGORITHM],
        options={"require": ["sub", "iat", "exp"]},
    )
    assert claims["sub"] == "admin"

    profile = client.get("/auth/me", headers=authorization(token_data["access_token"]))
    assert profile.status_code == 200
    assert profile.json() == {"id": user_id, "username": "admin", "role": "admin"}
    assert "password" not in profile.text
    assert "hash" not in profile.text


def test_usernames_are_unique_and_user_response_schema_excludes_hashes(auth_context):
    _, session_factory = auth_context
    add_user(session_factory)
    with session_factory() as session:
        duplicate = UserORM(
            username="admin",
            hashed_password=hash_password("another-private-password"),
            role="viewer",
            is_active=True,
        )
        session.add(duplicate)
        with pytest.raises(IntegrityError):
            session.commit()


def test_login_is_generic_for_unknown_user_wrong_password_and_malformed_hash(auth_context):
    client, session_factory = auth_context
    add_user(session_factory, stored_hash="not-a-valid-argon2-hash")

    unknown = login(client, "missing", "incorrect-password")
    malformed = login(client, "admin", "incorrect-password")
    wrong_password = login(client, "admin", "correct-horse-battery-8")

    assert [response.status_code for response in (unknown, malformed, wrong_password)] == [
        401,
        401,
        401,
    ]
    assert len({response.json()["detail"] for response in (unknown, malformed, wrong_password)}) == 1
    assert all(response.headers["www-authenticate"] == "Bearer" for response in (unknown, malformed, wrong_password))


@pytest.mark.parametrize(
    "token_kind",
    ["missing", "malformed", "expired", "missing_claim"],
)
def test_protected_reads_reject_missing_or_invalid_tokens(auth_context, token_kind):
    client, _ = auth_context
    now = datetime.now(timezone.utc)
    tokens = {
        "malformed": "not-a-jwt",
        "expired": signed_token("viewer", exp=now - timedelta(minutes=1)),
        "missing_claim": jwt.encode(
            {"sub": "viewer", "iat": now},
            JWT_SECRET_KEY,
            algorithm=JWT_ALGORITHM,
        ),
    }
    headers = authorization(tokens[token_kind]) if token_kind != "missing" else {}

    response = client.get("/devices", headers=headers)

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_tampered_token_and_deleted_or_inactive_users_are_rejected(auth_context):
    client, session_factory = auth_context
    inactive_id = add_user(session_factory, username="inactive", active=False)
    deleted_id = add_user(session_factory, username="deleted")
    with session_factory() as session:
        session.query(UserORM).filter(UserORM.id == deleted_id).delete()
        session.commit()

    valid_token = signed_token("viewer")
    header, payload, signature = valid_token.split(".")
    replacement = "a" if signature[0] != "a" else "b"
    tampered = ".".join((header, payload, replacement + signature[1:]))
    inactive = signed_token("inactive")
    deleted = signed_token("deleted")

    for token in (tampered, inactive, deleted):
        response = client.get("/alerts", headers=authorization(token))
        assert response.status_code == 401

    with session_factory() as session:
        assert session.query(UserORM).filter(UserORM.id == inactive_id).one().is_active is False
    assert login(client, "inactive").status_code == 401


def test_viewers_can_read_but_cannot_write_and_admins_can_write(auth_context):
    client, session_factory = auth_context
    add_user(session_factory, username="viewer", role="viewer")
    add_user(session_factory)
    with session_factory() as session:
        session.add(
            DeviceORM(
                device_id="RTR-001",
                name="Core router",
                device_type="router",
                ipv4_address="192.0.2.1",
                status="online",
            )
        )
        session.commit()

    viewer_token = login(client, "viewer") .json()["access_token"]
    admin_token = login(client).json()["access_token"]
    viewer_headers = authorization(viewer_token)
    admin_headers = authorization(admin_token)

    for endpoint in ("/devices", "/devices/summary", "/analytics/devices", "/alerts", "/devices/RTR-001"):
        assert client.get(endpoint, headers=viewer_headers).status_code == 200

    payload = {
        "device_id": "SWT-002",
        "device_type": "switch",
        "ipv4_address": "192.0.2.2",
    }
    assert client.post("/devices", json=payload, headers=viewer_headers).status_code == 403
    assert client.patch(
        "/devices/RTR-001/status",
        json={"status": "offline"},
        headers=viewer_headers,
    ).status_code == 403

    created = client.post("/devices", json=payload, headers=admin_headers)
    updated = client.patch(
        "/devices/RTR-001/status",
        json={"status": "offline"},
        headers=admin_headers,
    )
    assert created.status_code == 201
    assert updated.status_code == 200
    probed = client.get("/devices/RTR-001/probe", headers=viewer_headers)
    assert probed.status_code == 200

    with session_factory() as session:
        assert session.query(DeviceORM).count() == 2
        assert session.query(UserORM).count() == 2
        assert session.query(DeviceORM).filter(DeviceORM.device_id == "RTR-001").one().status == "offline"


def test_validation_error_does_not_echo_password(auth_context):
    client, _ = auth_context
    secret_input = "never-echo-this-password-" + "x" * 1100

    response = client.post(
        "/auth/login",
        json={"username": "admin", "password": secret_input},
    )

    assert response.status_code == 422
    assert secret_input not in response.text
    assert "input" not in response.json()["detail"][0]


def test_input_validation_and_safe_parameterized_search(auth_context):
    client, session_factory = auth_context
    add_user(session_factory)
    token = login(client).json()["access_token"]
    headers = authorization(token)

    invalid_ip = client.post(
        "/devices",
        json={
            "device_id": "bad",
            "device_type": "router",
            "ipv4_address": "256.1.1.1",
        },
        headers=headers,
    )
    blank_id = client.post(
        "/devices",
        json={
            "device_id": "   ",
            "device_type": "router",
            "ipv4_address": "192.0.2.4",
        },
        headers=headers,
    )
    assert invalid_ip.status_code == 422
    assert blank_id.status_code == 422


def test_security_headers_and_restricted_cors(auth_context):
    client, _ = auth_context
    allowed = client.get(
        "/health",
        headers={"Origin": "http://localhost:5173"},
    )
    rejected = client.get(
        "/health",
        headers={"Origin": "https://untrusted.example"},
    )
    preflight = client.options(
        "/devices",
        headers={
            "Origin": "http://127.0.0.1:5173",
            "Access-Control-Request-Method": "PATCH",
            "Access-Control-Request-Headers": "authorization,content-type",
        },
    )

    assert allowed.status_code == 200
    assert allowed.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert rejected.status_code == 200
    assert "access-control-allow-origin" not in rejected.headers
    assert preflight.status_code == 200
    assert preflight.headers["access-control-allow-origin"] == "http://127.0.0.1:5173"
    assert "PATCH" in preflight.headers["access-control-allow-methods"]
    for response in (allowed, rejected):
        assert response.headers["x-content-type-options"] == "nosniff"
        assert response.headers["x-frame-options"] == "DENY"
        assert response.headers["referrer-policy"] == "strict-origin-when-cross-origin"


def test_seed_is_idempotent_and_preserves_existing_account(auth_context, monkeypatch, capsys):
    client, session_factory = auth_context
    monkeypatch.setenv("DEMO_ADMIN_PASSWORD", "private-admin-password-2026")
    monkeypatch.setenv("DEMO_VIEWER_PASSWORD", "private-viewer-password-2026")

    assert seed_users(session_factory) == (2, 0)
    first_output = capsys.readouterr().out
    assert "2 created, 0 already existed, 2 total users" in first_output
    assert "private-" not in first_output

    for username, password, expected_role in (
        ("admin", "private-admin-password-2026", "admin"),
        ("viewer", "private-viewer-password-2026", "viewer"),
    ):
        response = login(client, username, password)
        assert response.status_code == 200
        profile = client.get(
            "/auth/me",
            headers=authorization(response.json()["access_token"]),
        )
        assert profile.status_code == 200
        assert profile.json()["role"] == expected_role
        assert "hashed_password" not in profile.json()

    with session_factory() as session:
        admin = session.query(UserORM).filter(UserORM.username == "admin").one()
        admin_hash = admin.hashed_password
        admin.role = "viewer"
        session.commit()

    assert seed_users(session_factory) == (0, 2)
    capsys.readouterr()
    with session_factory() as session:
        admin = session.query(UserORM).filter(UserORM.username == "admin").one()
        viewer = session.query(UserORM).filter(UserORM.username == "viewer").one()
        assert admin.hashed_password == admin_hash
        assert admin.role == "viewer"
        assert viewer.role == "viewer"
        assert session.query(UserORM).count() == 2


def test_seed_requires_private_passwords_with_minimum_length(auth_context, monkeypatch):
    _, session_factory = auth_context
    monkeypatch.delenv("DEMO_ADMIN_PASSWORD", raising=False)
    monkeypatch.delenv("DEMO_VIEWER_PASSWORD", raising=False)

    with pytest.raises(RuntimeError, match="Set DEMO_ADMIN_PASSWORD"):
        seed_users(session_factory)
    monkeypatch.setenv("DEMO_ADMIN_PASSWORD", "short")
    monkeypatch.setenv("DEMO_VIEWER_PASSWORD", "also-short")
    with pytest.raises(RuntimeError, match="at least 12 characters"):
        seed_users(session_factory)
    with session_factory() as session:
        assert session.query(UserORM).count() == 0

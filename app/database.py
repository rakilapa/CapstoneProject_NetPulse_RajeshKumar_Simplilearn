"""Database configuration and ORM models for NetPulse."""

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    Index,
    String,
    create_engine,
    inspect,
    text,
)
from sqlalchemy.orm import declarative_base, sessionmaker
import os
import uuid
from datetime import datetime, timezone

# Database URL - uses SQLite in project root
DATABASE_URL = "sqlite:///./netpulse.db"

# Create engine with thread-safety disabled for SQLite + sync FastAPI
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
    echo=False
)

# Session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class for ORM models
Base = declarative_base()


class DeviceORM(Base):
    """SQLAlchemy ORM model for Device."""
    __tablename__ = "devices"
    
    device_id = Column(String(50), primary_key=True, index=True)
    name = Column(String(100), nullable=False, default="", server_default="")
    device_type = Column(String(20), nullable=False)
    ipv4_address = Column(String(15), nullable=False)
    status = Column(String(20), nullable=False, default="online")
    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))


class AlertORM(Base):
    """SQLAlchemy ORM model for Alert."""
    __tablename__ = "alerts"
    
    id = Column(String(50), primary_key=True, index=True)
    device_id = Column(String(50), nullable=False, index=True)
    alert_type = Column(String(50), nullable=False)
    message = Column(String(500), nullable=False)
    timestamp = Column(String(50), nullable=False)
    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))


class UserORM(Base):
    """Local account records; only password hashes are stored."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role IN ('admin', 'viewer')", name="ck_users_role"),
    )

    id = Column(String(36), primary_key=True, default=lambda: uuid.uuid4().hex)
    username = Column(String(50), nullable=False, unique=True, index=True)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(10), nullable=False)
    is_active = Column(Boolean, nullable=False, default=True, server_default="1")
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )


LATEST_ALERTS_INDEX = Index(
    "ix_alerts_latest",
    AlertORM.timestamp.desc(),
    AlertORM.created_at.desc(),
    AlertORM.id.desc(),
)


def init_db():
    """Initialize database tables."""
    Base.metadata.create_all(bind=engine)
    LATEST_ALERTS_INDEX.create(bind=engine, checkfirst=True)
    columns = {column["name"] for column in inspect(engine).get_columns("devices")}
    if "name" not in columns:
        with engine.begin() as connection:
            connection.execute(
                text("ALTER TABLE devices ADD COLUMN name VARCHAR(100) NOT NULL DEFAULT ''")
            )
            connection.execute(text("UPDATE devices SET name = device_id WHERE name = ''"))


def get_db():
    """Get database session for dependency injection."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

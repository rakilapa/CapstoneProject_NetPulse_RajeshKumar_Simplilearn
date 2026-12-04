"""Database configuration and ORM models for NetPulse."""

from sqlalchemy import create_engine, Column, String, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker
import os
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
    name = Column(String(100), nullable=True)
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


def init_db():
    """Initialize database tables."""
    Base.metadata.create_all(bind=engine)


def get_db():
    """Get database session for dependency injection."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

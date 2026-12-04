from pydantic import BaseModel, Field, field_validator
from typing import Literal, List
from ipaddress import IPv4Address, AddressValueError


class DeviceRegister(BaseModel):
    """Model for registering a new device."""
    device_id: str = Field(..., min_length=1, max_length=50, description="Unique device identifier")
    name: str | None = Field(default=None, min_length=1, max_length=100, description="Device name")
    device_type: Literal["router", "switch", "server"] = Field(..., description="Type of device")
    ipv4_address: str = Field(..., min_length=1, max_length=15, description="IPv4 address of the device")

    @field_validator("device_id", "name", "ipv4_address", mode="before")
    @classmethod
    def strip_text_fields(cls, value):
        return value.strip() if isinstance(value, str) else value
    
    @field_validator("ipv4_address")
    @classmethod
    def validate_ipv4(cls, v: str) -> str:
        try:
            IPv4Address(v)
        except AddressValueError as exc:
            raise ValueError("Invalid IPv4 address") from exc
        return v


class DeviceStatusUpdate(BaseModel):
    """Model for updating device status."""
    status: Literal["online", "offline"] = Field(..., description="New status of the device")


class Device(BaseModel):
    """Model representing a device in the system."""
    device_id: str
    device_type: str
    ipv4_address: str
    status: str
    name: str = ""


class Alert(BaseModel):
    """Model representing an alert."""
    device_id: str
    alert_type: str
    message: str
    timestamp: str


class DeviceSummary(BaseModel):
    """Summary of devices and their statuses."""
    total_devices: int = Field(..., description="Total number of devices")
    online_count: int = Field(..., description="Number of online devices")
    offline_count: int = Field(..., description="Number of offline devices")
    device_types: List[str] = Field(..., description="Unique device types in the fleet")


class ProbeResult(BaseModel):
    """Result of a device probe."""
    device_id: str = Field(..., description="The device that was probed")
    status: str = Field(..., description="Current status of the device (simulated)")
    response_time_ms: float = Field(..., description="Simulated response time in milliseconds")
    reachable: bool = Field(..., description="Whether the device is reachable (simulated)")


class DeviceAnalyticsSummary(BaseModel):
    """Fleet totals and repeated-alert count."""
    total_devices: int
    online_devices: int
    offline_devices: int
    total_alerts: int
    repeated_alert_device_count: int


class DeviceTypeAnalytics(BaseModel):
    """Device count grouped by type and status."""
    device_type: str
    total_devices: int
    online_count: int
    offline_count: int


class DeviceAlertAnalytics(BaseModel):
    """Alert count and latest alert timestamp for one device."""
    device_id: str
    device_name: str
    alert_count: int
    latest_alert_at: str | None


class LatestDeviceAlert(BaseModel):
    """An alert enriched with its device name."""
    id: str
    device_id: str
    device_name: str
    alert_type: str
    message: str
    timestamp: str


class DeviceAnalytics(BaseModel):
    """Read-only analytics returned by the device analytics endpoint."""
    summary: DeviceAnalyticsSummary
    devices_by_type: list[DeviceTypeAnalytics]
    alert_counts_by_device: list[DeviceAlertAnalytics]
    repeated_alert_devices: list[DeviceAlertAnalytics]
    latest_alerts: list[LatestDeviceAlert]

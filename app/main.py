from fastapi import FastAPI
from app.repository import InMemoryDeviceRepository
from app.service import DeviceService
from app import routes

app = FastAPI(title="NetPulse", description="Network Monitoring Architecture")

# Initialize repository and service
repository = InMemoryDeviceRepository()
service = None


def on_offline_alert(device_id: str):
    """Callback function when a device goes offline."""
    if service:
        service.record_alert(device_id, "offline", f"Device {device_id} changed status from online to offline")


service = DeviceService(repository, on_offline_alert=on_offline_alert)
routes.set_service(service)

# Include routes
app.include_router(routes.router)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)

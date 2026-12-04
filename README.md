# NetPulse - Network Monitoring Architecture

A modular FastAPI application for registering network devices (routers, switches, servers), tracking their status, and recording alerts when devices transition from online to offline.

## Project Structure

```
├── app/
│   ├── __init__.py              # Package initialization
│   ├── main.py                  # FastAPI application entry point
│   ├── models.py                # Pydantic models for validation
│   ├── repository.py            # In-memory data storage layer
│   ├── service.py               # Business logic and rules
│   └── routes.py                # REST API endpoints
├── test_service.py              # Unit tests for service layer
├── requirements.txt             # Python dependencies
├── pytest.ini                   # Pytest configuration
└── README.md                    # This file
```

## Architecture

### Layered Design

NetPulse follows a clean, modular monolithic architecture with clear separation of concerns:

1. **Routes Layer** (`routes.py`)
   - Exposes 6 REST endpoints
   - Handles HTTP requests/responses
   - Delegates all business logic to the service layer

2. **Service Layer** (`service.py`)
   - Implements all business rules
   - Detects device status transitions (online → offline)
   - Triggers alert callbacks
   - Never directly modifies data structures

3. **Repository Layer** (`repository.py`)
   - Manages all in-memory data access
   - Provides abstraction for data storage
   - Can be replaced with database storage in production

4. **Models Layer** (`models.py`)
   - Defines Pydantic models for validation
   - Enforces IPv4 format validation
   - Restricts device types to: router, switch, server
   - Restricts status to: online, offline

## API Endpoints

### 1. Health Check
- **Endpoint**: `GET /health`
- **Response**: `{"status": "ok"}`
- **Status Code**: 200

### 2. Register Device
- **Endpoint**: `POST /devices`
- **Request Body**:
  ```json
  {
    "device_id": "RTR-101",
    "device_type": "router",
    "ipv4_address": "192.168.1.1"
  }
  ```
- **Response**: Device object with status set to "online"
- **Status Code**: 201 (Created) or 409 (Conflict if already exists)

### 3. List All Devices
- **Endpoint**: `GET /devices`
- **Response**: Array of device objects
- **Status Code**: 200

### 4. Get Specific Device
- **Endpoint**: `GET /devices/{device_id}`
- **Response**: Device object
- **Status Code**: 200 or 404 (Not Found)

### 5. Update Device Status
- **Endpoint**: `PATCH /devices/{device_id}/status`
- **Request Body**:
  ```json
  {
    "status": "offline"
  }
  ```
- **Response**: Updated device object
- **Status Code**: 200 or 404 (Not Found)
- **Alert Logic**: Only triggers an alert when transitioning from online → offline

### 6. List All Alerts
- **Endpoint**: `GET /alerts`
- **Response**: Array of alert objects
- **Status Code**: 200

## Alert Logic

Alerts are recorded only when a device transitions from **online** to **offline**:

- **First transition (online → offline)**: Alert is recorded
- **Staying offline (offline → offline)**: No new alert is created
- **Staying online (online → online)**: No alert is created
- **Coming back online (offline → online)**: No alert is created (future feature)

## Setup & Usage

### Prerequisites

- Python 3.10+
- pip

### Installation

```bash
# Create virtual environment
python3 -m venv .venv

# Activate virtual environment
source .venv/bin/activate  # On macOS/Linux
# or
.venv\Scripts\activate     # On Windows

# Install dependencies
pip install -r requirements.txt
```

### Running the Server

```bash
cd /path/to/project
source .venv/bin/activate
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

The API will be available at: `http://127.0.0.1:8000`

Swagger UI: `http://127.0.0.1:8000/docs`

OpenAPI Schema: `http://127.0.0.1:8000/openapi.json`

### Running Tests

```bash
python -m pytest test_service.py -v
```

All 11 tests should pass, covering:
- Device registration
- Duplicate device prevention
- Status updates
- Offline alert creation on transition
- Alert prevention for redundant updates
- Device and alert listing

## In-Memory Data Storage

The application uses in-memory storage with Python dictionaries and lists:

- **Devices**: Stored in `InMemoryDeviceRepository.devices` (dict)
- **Alerts**: Stored in `InMemoryDeviceRepository.alerts` (list)

**Important**: Data is cleared when the application restarts. For production use, replace the repository with a database implementation.

## Migration Path to Database

The repository pattern enables easy database integration:

1. Create a new `DatabaseDeviceRepository` class implementing the same interface
2. Replace the repository initialization in `app/main.py`
3. All service and route logic remains unchanged

Example:
```python
# In app/main.py
# repository = InMemoryDeviceRepository()  # Remove
repository = PostgreSQLRepository()  # Add
```

## Walkthrough Scenario

### Step 1: Register Device
```bash
curl -X POST http://127.0.0.1:8000/devices \
  -H "Content-Type: application/json" \
  -d '{
    "device_id": "RTR-101",
    "device_type": "router",
    "ipv4_address": "192.168.1.1"
  }'
```
Expected: HTTP 201, device with status "online"

### Step 2: Change Status to Offline
```bash
curl -X PATCH http://127.0.0.1:8000/devices/RTR-101/status \
  -H "Content-Type: application/json" \
  -d '{"status": "offline"}'
```
Expected: HTTP 200, device with status "offline"

### Step 3: Check Alerts
```bash
curl http://127.0.0.1:8000/alerts
```
Expected: Array with 1 alert for RTR-101

### Step 4: Update Again (Stay Offline)
```bash
curl -X PATCH http://127.0.0.1:8000/devices/RTR-101/status \
  -H "Content-Type: application/json" \
  -d '{"status": "offline"}'
curl http://127.0.0.1:8000/alerts
```
Expected: HTTP 200, alert count remains 1 (no duplicate)

### Step 5: Try Registering Duplicate
```bash
curl -X POST http://127.0.0.1:8000/devices \
  -H "Content-Type: application/json" \
  -d '{
    "device_id": "RTR-101",
    "device_type": "router",
    "ipv4_address": "192.168.1.1"
  }'
```
Expected: HTTP 409 Conflict

## Validation Features

- **IPv4 Address**: Validates format (XXX.XXX.XXX.XXX) and octet ranges (0-255)
- **Device Type**: Only accepts "router", "switch", or "server"
- **Status**: Only accepts "online" or "offline"
- **Device ID**: Required, max 50 characters
- **HTTP 422**: Returned for validation errors

## Testing

The test suite covers:

1. **Device Registration**
   - Successful registration with correct status
   - Duplicate device prevention
   - Device retrieval

2. **Status Updates**
   - Successful status change
   - Error handling for non-existent devices

3. **Alert Management**
   - Alert creation on online→offline transition
   - Alert prevention on offline→offline transition
   - Alert prevention on online→online transition

4. **List Operations**
   - Retrieving all devices
   - Retrieving all alerts

Each test uses an isolated `InMemoryDeviceRepository` to ensure test independence and prevent state sharing.

## Architecture Benefits

1. **Modularity**: Each layer has a single responsibility
2. **Testability**: Service logic can be tested without HTTP overhead
3. **Maintainability**: Clear separation makes changes easier
4. **Extensibility**: New storage backends can be added without changing routes or service
5. **Scalability**: Repository pattern allows migration to distributed systems

## Future Enhancements

- Database persistence (PostgreSQL, MongoDB)
- Alert severity levels
- Recurring offline status tracking
- Device recovery alerts (offline → online)
- Webhook notifications
- Device grouping and hierarchies
- Performance metrics and dashboards

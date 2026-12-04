# NetPulse - Network Monitoring Architecture

A modular FastAPI application for registering network devices (routers, switches, servers), tracking their status, and recording alerts when devices transition from online to offline. Includes advanced features for device summaries and simulated network probing with async/await patterns.

## Project Structure

```
├── app/
│   ├── __init__.py              # Package initialization
│   ├── main.py                  # FastAPI application entry point
│   ├── models.py                # Pydantic models for validation
│   ├── repository.py            # In-memory data storage layer with Protocol
│   ├── database.py              # SQLAlchemy ORM models and database setup (Hands-on 3)
│   ├── sql_repository.py        # SQLite repository implementation (Hands-on 3)
│   ├── service.py               # Business logic and rules
│   └── routes.py                # REST API endpoints
├── examples/
│   ├── __init__.py              # Package initialization
│   ├── async_probe_demo.py       # Async probing demo (sequential vs concurrent)
│   └── sqlite_crud_demo.py       # SQLite CRUD demonstration (Hands-on 3)
├── tests/
│   ├── test_sqlite_persistence.py # Database persistence tests (Hands-on 3)
├── test_service.py              # Unit tests for service layer (19 tests)
├── requirements.txt             # Python dependencies
├── pytest.ini                   # Pytest configuration
├── .gitignore                   # Git ignore rules
└── README.md                    # This file
```

## Architecture

### Layered Design

NetPulse follows a clean, modular monolithic architecture with clear separation of concerns:

1. **Routes Layer** (`routes.py`)
   - Exposes 7 REST endpoints
   - Handles HTTP requests/responses
   - Delegates all business logic to the service layer

2. **Service Layer** (`service.py`)
   - Implements all business rules
   - Detects device status transitions (online → offline)
   - Triggers alert callbacks
   - Provides device summaries with collection-based aggregation
   - Simulates async device probing without changing device state
   - Never directly modifies data structures

3. **Repository Layer** (`repository.py`)
   - Manages all in-memory data access
   - Provides abstraction via Protocol interface (Python structural typing)
   - Can be replaced with database storage in production without changing service or routes

4. **Models Layer** (`models.py`)
   - Defines Pydantic models for validation
   - Enforces IPv4 format validation
   - Restricts device types to: router, switch, server
   - Restricts status to: online, offline
   - Includes DeviceSummary and ProbeResult models

### Protocol-Based Abstraction

The `DeviceRepository` Protocol defines the interface contract:
```python
class DeviceRepository(Protocol):
    def add_device(self, device: Device) -> Device: ...
    def get_device(self, device_id: str) -> Optional[Device]: ...
    def update_device_status(self, device_id: str, status: str) -> Device: ...
    def get_all_devices(self) -> list: ...
    def add_alert(self, alert: Alert) -> Alert: ...
    def get_all_alerts(self) -> list: ...
```

This enables structural typing without explicit inheritance, making it easy to add database implementations in the future.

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

### 3. Get Device Summary (NEW)
- **Endpoint**: `GET /devices/summary`
- **Response**:
  ```json
  {
    "total_devices": 2,
    "online_count": 1,
    "offline_count": 1,
    "device_types": ["router", "switch"]
  }
  ```
- **Status Code**: 200
- **Implementation**: Uses Python collections (dict counting, set deduplication) for efficient aggregation

### 4. List All Devices
- **Endpoint**: `GET /devices`
- **Response**: Array of device objects
- **Status Code**: 200

### 5. Get Specific Device
- **Endpoint**: `GET /devices/{device_id}`
- **Response**: Device object
- **Status Code**: 200 or 404 (Not Found)

### 6. Probe Device (NEW)
- **Endpoint**: `GET /devices/{device_id}/probe`
- **Response**:
  ```json
  {
    "device_id": "RTR-101",
    "status": "online",
    "response_time_ms": 42.5,
    "reachable": true
  }
  ```
- **Status Code**: 200 or 404 (Not Found)
- **Important**: Probe is simulated and does NOT change device status
- **Async**: Uses `asyncio.sleep()` to simulate network wait without blocking

### 7. Update Device Status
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

### 8. List All Alerts
- **Endpoint**: `GET /alerts`
- **Response**: Array of alert objects
- **Status Code**: 200

## Alert Logic

Alerts are recorded only when a device transitions from **online** to **offline**:

- **First transition (online → offline)**: Alert is recorded
- **Staying offline (offline → offline)**: No new alert is created
- **Staying online (online → online)**: No alert is created
- **Coming back online (offline → online)**: No alert is created (future feature)

## Centralized Error Handling

The application uses FastAPI exception handlers for consistent error responses:

```python
@app.exception_handler(ValueError)
async def value_error_handler(request: Request, exc: ValueError):
    # Returns 409 for "already exists" errors
    # Returns 404 for "not found" errors
    # Returns 400 for other ValueError instances
```

This centralizes error handling logic and ensures consistent HTTP status codes across all endpoints.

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
# Run all tests (service tests + SQLite persistence tests)
python -m pytest -v

# Run only service tests (Hands-on 1-2)
python -m pytest test_service.py -v

# Run only SQLite persistence tests (Hands-on 3)
python -m pytest tests/test_sqlite_persistence.py -v

# Run with quiet output
python -m pytest -q
```

**Important**: Tests use isolated in-memory SQLite databases and do NOT modify the production `netpulse.db` file.

Test Coverage:

**Original Tests (19)**:
- Device registration (3 tests)
- Status updates (2 tests)
- Offline alerts (3 tests)
- List operations (2 tests)
- Device summary (3 tests: empty, with devices, sorted types)
- Device probing (5 tests: online, offline, nonexistent, no-status-change, concurrent)

**SQLite Persistence Tests (16) - Hands-on 3**:
- CRUD operations (5 tests: create, read, update, delete, list)
- Alert creation and persistence (2 tests)
- Transaction atomicity (4 tests: atomic update, duplicate prevention, transition logic)
- Persistence across queries (2 tests)
- Error handling (3 tests)

**Total**: 35 tests covering both in-memory and database backends

### Running Async Probe Demo

```bash
python -m examples.async_probe_demo
```

This demonstrates:
- Sequential probing (simulates blocking I/O)
- Concurrent probing (simulates non-blocking async I/O)
- Performance comparison showing speedup from concurrency

Example output:
```
Sequential total time: 0.65s
Concurrent total time: 0.45s
Speedup: 1.4x faster with concurrent probing
```

### Running SQLite CRUD Demo (Hands-on 3)

```bash
python -m examples.sqlite_crud_demo
```

Demonstrates SQLite database operations:
- **CREATE**: Register devices that persist in database
- **READ**: Query existing devices from SQLite
- **UPDATE**: Change status (triggers alerts atomically)
- **DELETE**: Clean up data while maintaining data integrity
- **TRANSACTION**: Device status and alert creation are atomic

Example output shows:
- Creating demo devices in production database
- Verifying data persists after operations
- Demonstrating alert creation on status transitions
- Atomic transaction behavior
- Proper cleanup of test data

## In-Memory Data Storage

**Hands-on 1-2**: The application initially used in-memory storage with Python dictionaries and lists:

- **Devices**: Stored in `InMemoryDeviceRepository.devices` (dict)
- **Alerts**: Stored in `InMemoryDeviceRepository.alerts` (list)

**Important**: Data was cleared when the application restarted.

## SQLite Database Integration (Hands-on 3)

**Hands-on 3** replaced in-memory storage with persistent SQLite database:

### Database Persistence

- **Database File**: `netpulse.db` (SQLite file at project root)
- **Tables**: 
  - `devices`: Stores device information (device_id, device_type, ipv4_address, status)
  - `alerts`: Stores alert history (id, device_id, alert_type, message, timestamp)
- **Data Persistence**: Data persists across application restarts
- **Atomic Transactions**: Device status updates and alert creation are atomic

### Implementation Details

1. **ORM Models** (`app/database.py`):
   - `DeviceORM`: SQLAlchemy model mapping to devices table
   - `AlertORM`: SQLAlchemy model mapping to alerts table
   - Separate from Pydantic models to keep domain logic pure

2. **Repository Implementation** (`app/sql_repository.py`):
   - `SQLAlchemyDeviceRepository` implements the `DeviceRepository` Protocol
   - Converts between ORM models (database) and Pydantic models (API)
   - Handles duplicate prevention and proper error handling

3. **Dependency Injection**:
   - FastAPI `Depends(get_db)` provides database session per request
   - Session is automatically closed after endpoint completes
   - SQLAlchemy 2.x modern patterns with sync/async compatibility

### ASGI Runtime Concepts

- **ASGI**: Asynchronous Server Gateway Interface enables async FastAPI endpoints
- **SQLAlchemy Sync Mode**: Uses `create_engine(..., check_same_thread=False)` for SQLite compatibility
- **Session Management**: SQLAlchemy sessions are lightweight and scoped per-request
- **Connection Pooling**: Built-in connection pooling manages database connections efficiently

### Git Ignore

The `.gitignore` file includes:
- `netpulse.db` and `netpulse.db-journal` (SQLite database files should NOT be committed)
- Each developer/environment maintains its own database
- Production deployment handles database initialization separately

## Migration Path to Database

**Hands-on 1-2** used the repository pattern for in-memory storage. **Hands-on 3** replaced it with SQLite:

The original architecture enables easy database integration via Protocol-based abstraction:

1. **Interface Contract** (`DeviceRepository` Protocol):
   - `add_device(device: Device) -> Device`
   - `get_device(device_id: str) -> Optional[Device]`
   - `update_device_status(device_id: str, status: str) -> Device`
   - `get_all_devices() -> list`
   - `add_alert(alert: Alert) -> Alert`
   - `get_all_alerts() -> list`

2. **Implementations** (Duck Typing - no inheritance needed):
   - `InMemoryDeviceRepository`: Python dict/list storage (Hands-on 1-2)
   - `SQLAlchemyDeviceRepository`: SQLite + SQLAlchemy (Hands-on 3)

3. **Swapping Backends**: All service and route logic remains unchanged

Example in `app/main.py`:
```python
# Hands-on 1-2:
# repository = InMemoryDeviceRepository()

# Hands-on 3:
# repository = SQLAlchemyDeviceRepository(session)
# (Injected via FastAPI Depends instead of initialization)
```

Future databases (PostgreSQL, MongoDB) only require implementing the Protocol—no changes to service or routes.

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

### Step 2: Get Summary
```bash
curl http://127.0.0.1:8000/devices/summary
```
Expected: HTTP 200, 1 total device, 1 online, 0 offline

### Step 3: Probe Device (No Status Change)
```bash
curl http://127.0.0.1:8000/devices/RTR-101/probe
```
Expected: HTTP 200, response time and reachable status

### Step 4: Change Status to Offline
```bash
curl -X PATCH http://127.0.0.1:8000/devices/RTR-101/status \
  -H "Content-Type: application/json" \
  -d '{"status": "offline"}'
```
Expected: HTTP 200, device with status "offline"

### Step 5: Check Alerts
```bash
curl http://127.0.0.1:8000/alerts
```
Expected: Array with 1 alert for RTR-101

### Step 6: Update Again (Stay Offline)
```bash
curl -X PATCH http://127.0.0.1:8000/devices/RTR-101/status \
  -H "Content-Type: application/json" \
  -d '{"status": "offline"}'
curl http://127.0.0.1:8000/alerts
```
Expected: HTTP 200, alert count remains 1 (no duplicate)

### Step 7: Try Registering Duplicate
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

1. **Device Registration** (3 tests)
   - Successful registration with correct status
   - Duplicate device prevention
   - Device retrieval

2. **Status Updates** (2 tests)
   - Successful status change
   - Error handling for non-existent devices

3. **Alert Management** (3 tests)
   - Alert creation on online→offline transition
   - Alert prevention on offline→offline transition
   - Alert prevention on online→online transition

4. **List Operations** (2 tests)
   - Retrieving all devices
   - Retrieving all alerts

5. **Device Summary** (3 tests)
   - Summary with no devices
   - Summary with multiple devices and mixed statuses
   - Device types returned sorted

6. **Device Probing** (5 tests)
   - Probing online device
   - Probing offline device
   - Error handling for non-existent devices
   - Verification that probe doesn't change device status
   - Concurrent probing of multiple devices

Each test uses an isolated `InMemoryDeviceRepository` to ensure test independence and prevent state sharing. Async tests are marked with `@pytest.mark.asyncio` for proper event loop handling.

## Architecture Benefits

1. **Modularity**: Each layer has a single responsibility
2. **Testability**: Service logic can be tested without HTTP overhead
3. **Maintainability**: Clear separation makes changes easier
4. **Extensibility**: Repository Protocol enables duck typing for database implementations
5. **Scalability**: Repository pattern allows migration to distributed systems
6. **Concurrency**: Async/await support for I/O-bound operations (probing, future database I/O)
7. **Type Safety**: Pydantic validation and Protocol structural typing

## Capstone 5: Device Inventory Dashboard

The existing FastAPI application now supports optional `status`, `device_type`, and
`search` query parameters on `GET /devices`, plus `limit` (1–100) and `offset`
(0 or greater). Results are sorted by device ID before pagination. Omitting both
pagination parameters returns all matches; supplying only `offset` uses a default
page size of 20. Device names are optional when registering a device and default
to its ID for existing clients and records.

Run `python scripts/seed_devices.py` to add the 15 demo devices. Re-running the
script skips demo records already present and leaves other devices unchanged.

### Run the backend and dashboard

If the project virtual environment has not been created, run this once in VS
Code Terminal 1 from the project root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Then start the backend in Terminal 1:

```bash
source .venv/bin/activate
python -m uvicorn app.main:app --reload
```

In VS Code Terminal 2, from the project root:

```bash
cd frontend
npm install
npm run dev
```

Open the Vite URL shown in Terminal 2 (normally `http://localhost:5173`). The
dashboard fetches live data from the backend through the Vite development proxy.
To verify a production build, run `npm run build` in `frontend/`.

## Capstone 7: SQLite analytics

`GET /analytics/devices` returns fleet totals, grouped device-type/status counts,
per-device alert counts, repeated-alert devices, and the ten latest alerts. The
endpoint is read-only and uses the existing SQLite `devices` and `alerts` tables.
The dashboard loads these analytics from the API and refreshes them after device
registration.

The analytics demo-alert seed requires the existing Capstone 5 demo devices.
Back up `netpulse.db` before the first seed, then run this command from the
project root:

```bash
python scripts/seed_demo_alerts.py
```

The four alerts use stable IDs and `[DEMO-HO7]` message markers; repeated runs
skip existing demo alerts. To remove only these demo alerts:

```bash
python scripts/seed_demo_alerts.py --cleanup
```

Open `http://127.0.0.1:8000/docs` to inspect `GET /analytics/devices`, and
`http://localhost:5173/` to verify device distribution, repeated alerts, and the
latest-alert list. SQLite's `PRAGMA integrity_check` can confirm database
integrity after seeding or cleanup.

## Future Enhancements

- Database persistence (PostgreSQL, MongoDB)
- Alert severity levels
- Recurring offline status tracking
- Device recovery alerts (offline → online)
- Webhook notifications
- Device grouping and hierarchies
- Performance metrics and dashboards
- Real network probing with ICMP/TCP
- Scheduled probe intervals
- Performance monitoring and profiling

# NetPulse Architecture Explanation

## Overview

NetPulse is a **modular monolithic FastAPI application** that demonstrates clean architecture principles through layered design and separation of concerns. This document explains how each component works and why this architecture is optimal for the requirements.

---

## Why This Architecture?

### Benefits of Layered Design

1. **Testability**: Service logic can be tested without HTTP overhead
2. **Maintainability**: Changes to one layer don't cascade to others
3. **Flexibility**: Can swap implementations (e.g., in-memory → database)
4. **Scalability**: Clear boundaries make it easy to add features
5. **Reusability**: Service logic can be used in multiple contexts (REST API, CLI, etc.)

---

## Component Architecture

### 1. Routes Layer (HTTP Interface)

**File**: `app/routes.py`

**Responsibility**: Handle HTTP requests and responses

```python
@router.post("/devices", status_code=201)
async def register_device(device_register: DeviceRegister):
    try:
        device = service.register_device(device_register)
        return device
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))
```

**Key Points**:
- Validates HTTP input format
- Calls service methods
- Translates exceptions to HTTP status codes
- Returns JSON responses
- **Never accesses repository directly**
- **Never implements business logic**

**When to change**:
- Adding new endpoints
- Changing API documentation
- Modifying request/response formats

**When NOT to change**:
- Changing business rules
- Modifying data storage

---

### 2. Service Layer (Business Logic)

**File**: `app/service.py`

**Responsibility**: Implement business rules and orchestrate operations

```python
def update_device_status(self, device_id: str, status_update: DeviceStatusUpdate) -> Device:
    device = self.repository.get_device(device_id)
    if device is None:
        raise ValueError(f"Device {device_id} not found")
    
    old_status = device.status
    new_status = status_update.status
    
    # Update the status
    updated_device = self.repository.update_device_status(device_id, new_status)
    
    # Trigger alert if transitioning from online to offline
    if old_status == "online" and new_status == "offline":
        if self.on_offline_alert:
            self.on_offline_alert(device_id)
    
    return updated_device
```

**Key Points**:
- Detects state transitions (online → offline)
- Implements alert logic
- Never modifies dictionaries directly
- Uses repository for all data access
- Accepts callback for alert generation
- **Independent of HTTP framework**

**When to change**:
- Modifying business rules
- Adding new validation
- Changing alert conditions

**When NOT to change**:
- Adding new API endpoints (routes layer handles this)
- Changing data storage (repository layer handles this)

---

### 3. Repository Layer (Data Access)

**File**: `app/repository.py`

**Responsibility**: Manage data storage and provide abstraction

```python
class InMemoryDeviceRepository:
    def __init__(self):
        self.devices: Dict[str, Device] = {}
        self.alerts: List[Alert] = []
    
    def add_device(self, device: Device) -> Device:
        if device.device_id in self.devices:
            raise ValueError(f"Device {device.device_id} already exists")
        self.devices[device.device_id] = device
        return device
    
    def update_device_status(self, device_id: str, status: str) -> Device:
        if device_id not in self.devices:
            raise ValueError(f"Device {device_id} not found")
        self.devices[device_id].status = status
        return self.devices[device_id]
```

**Key Points**:
- Encapsulates data storage (in-memory dictionaries/lists)
- Provides clean interface (methods, not direct access)
- Handles data validation
- **Can be replaced with database implementation**

**Production Version Example**:
```python
class DatabaseDeviceRepository:
    def __init__(self, db_connection):
        self.db = db_connection
    
    def add_device(self, device: Device) -> Device:
        query = "INSERT INTO devices ..."
        self.db.execute(query)
        return device
    
    # Same interface, different implementation!
```

**When to change**:
- Changing data storage mechanism
- Adding indexes or caching
- Modifying persistence logic

**When NOT to change**:
- Modifying business rules (service layer)
- Adding new endpoints (routes layer)

---

### 4. Models Layer (Data Contracts)

**File**: `app/models.py`

**Responsibility**: Define data structures and validation

```python
class DeviceRegister(BaseModel):
    device_id: str = Field(..., min_length=1, max_length=50)
    device_type: Literal["router", "switch", "server"]
    ipv4_address: str
    
    @field_validator("ipv4_address")
    @classmethod
    def validate_ipv4(cls, v: str) -> str:
        # Validate format and octet ranges
        ...
```

**Key Points**:
- Uses Pydantic for automatic validation
- Returns HTTP 422 for invalid inputs
- Defines allowed values (Literal types)
- Validates IPv4 format
- **Independent of HTTP and storage**

---

## Data Flow

### Device Registration Flow

```
Client Request (HTTP)
        ↓
    routes.py
  - Parse JSON
  - Validate basic structure (Pydantic)
        ↓
    service.py
  - Create Device with status="online"
  - Validate business rules
        ↓
    repository.py
  - Check if device_id exists
  - Store device in dictionary
        ↓
    Response (JSON + HTTP 201)
```

### Status Update with Alert Flow

```
Client Request (HTTP: PATCH /devices/{id}/status)
        ↓
    routes.py
  - Parse JSON
  - Call service.update_device_status()
        ↓
    service.py
  - Get old device status
  - Update status via repository
  - Detect transition: online→offline
  - Call on_offline_alert(device_id)
        ↓
    service.py (callback)
  - Call service.record_alert()
        ↓
    repository.py
  - Store alert in list
        ↓
    Response (Updated device + HTTP 200)
```

---

## Testability Through Layered Design

### Service Layer Testing (No HTTP Required)

```python
def test_online_to_offline_triggers_alert():
    # Create fresh repository for this test
    repository = InMemoryDeviceRepository()
    
    # Create service with mock alert tracking
    alerts = []
    service = DeviceService(
        repository,
        on_offline_alert=lambda device_id: alerts.append(device_id)
    )
    
    # Test business logic directly
    device = service.register_device(...)
    service.update_device_status("RTR-101", ...)
    
    # Verify alert was triggered
    assert len(alerts) == 1
    assert alerts[0] == "RTR-101"
```

**Benefits**:
- Fast execution (no HTTP overhead)
- Easy to mock dependencies
- Clear test failures
- Each test is independent
- Can run hundreds in seconds

---

## Migration Path: In-Memory to Database

### Current Setup (In-Memory)

```python
# app/main.py
repository = InMemoryDeviceRepository()
service = DeviceService(repository, on_offline_alert=...)
routes.set_service(service)
```

### Production Setup (Database)

```python
# app/main.py
db = PostgreSQLConnection("postgresql://...")
repository = PostgreSQLRepository(db)
service = DeviceService(repository, on_offline_alert=...)
routes.set_service(service)
```

**NO CHANGES REQUIRED TO**:
- `service.py`
- `routes.py`
- `models.py`

**Only requirement**: New repository class implementing same interface

---

## Separation of Concerns

| Layer | Responsibility | Should Know About |
|-------|-----------------|-------------------|
| Routes | HTTP handling | Models, Service |
| Service | Business rules | Models, Repository |
| Repository | Data storage | Models |
| Models | Data validation | (Nothing) |

**Key Rule**: Each layer only depends on layers BELOW it, never above.

---

## Why This Design is "Modular Monolith"

### Monolithic Aspects
- Single codebase
- Single deployment
- Shared database
- In-memory state management

### Modular Aspects
- Clear layer boundaries
- Independent testing
- Swappable implementations
- Reusable components

### Future Scalability
If needed, can migrate to microservices:

```
# Monolith today
┌────────────────────────────┐
│   Routes + Service         │
│   (Device Management)      │
└────────────────────────────┘

# Microservices tomorrow
┌──────────────────┐    ┌──────────────────┐
│ Device Service   │    │ Alert Service    │
│ (REST API)       │    │ (Message Queue)  │
└──────────────────┘    └──────────────────┘
```

Each service would have its own repository implementation.

---

## Why Not Other Patterns?

### Why Not MVC?
- MVC mixes concerns (View = Routes + models)
- Harder to test business logic

### Why Not Direct Database Access?
- Routes would know about database
- Hard to test without database
- Can't use in-memory storage

### Why Not Event-Driven?
- Overkill for simple use case
- More complex testing
- Harder to debug

**Layered architecture is perfect for this scale!**

---

## Best Practices Demonstrated

✅ **Single Responsibility**: Each layer has one job  
✅ **Dependency Inversion**: Service depends on abstract repository interface  
✅ **DRY (Don't Repeat Yourself)**: Validation in models, used everywhere  
✅ **Loose Coupling**: Layers communicate through clean interfaces  
✅ **High Cohesion**: Related code is grouped together  
✅ **Testability**: Can test each layer independently  
✅ **Maintainability**: Easy to find and modify code  
✅ **Extensibility**: Easy to add features without breaking existing code  

---

## Conclusion

The NetPulse architecture demonstrates that **good design doesn't require complexity**. By clearly separating concerns into layers, we achieve:

1. ✅ Testable code (11 passing tests)
2. ✅ Maintainable code (clear responsibilities)
3. ✅ Flexible code (easy to swap implementations)
4. ✅ Scalable code (can grow to handle new requirements)

This same pattern can be applied to any Python backend application, from simple scripts to enterprise systems.

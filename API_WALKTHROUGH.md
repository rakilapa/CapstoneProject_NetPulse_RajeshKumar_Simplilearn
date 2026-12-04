# NetPulse API Walkthrough Guide

## Exact Test Scenario (As per Lab Requirements)

This document provides the exact workflow from Step 6 of the Capstone Hands-on 1 instructions.

---

## Setup

1. Start the FastAPI server:
```bash
cd /Users/rakilapa/Documents/CapstoneProject_Netpulse_Rajesh_Simplilearn
source .venv/bin/activate
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

2. Access Swagger UI:
```
http://127.0.0.1:8000/docs
```

---

## Step 6 - Exact Learner Inputs in Swagger

### 1. Register Device

**Endpoint**: `POST /devices`

**Method**: Select "Try it out" button in Swagger UI

**Request Body** (Paste this JSON):
```json
{
  "device_id": "RTR-101",
  "device_type": "router",
  "ipv4_address": "192.168.1.1"
}
```

**Execute**: Click "Execute" button

**Expected Response**:
- **HTTP Status**: 201 Created ✅
- **Response Body**:
```json
{
  "device_id": "RTR-101",
  "device_type": "router",
  "ipv4_address": "192.168.1.1",
  "status": "online"
}
```

**What to Verify**:
- Status code is 201
- Device status is "online" by default
- Device is successfully registered

---

### 2. Change Status to Offline

**Endpoint**: `PATCH /devices/{device_id}/status`

**Method**: Select "Try it out" button in Swagger UI

**Path Parameter**:
- **device_id**: Enter `RTR-101`

**Request Body** (Paste this JSON):
```json
{
  "status": "offline"
}
```

**Execute**: Click "Execute" button

**Expected Response**:
- **HTTP Status**: 200 OK ✅
- **Response Body**:
```json
{
  "device_id": "RTR-101",
  "device_type": "router",
  "ipv4_address": "192.168.1.1",
  "status": "offline"
}
```

**What to Verify**:
- Status code is 200
- Device status changed from "online" to "offline"
- This is the first online→offline transition

---

### 3. Check Alert

**Endpoint**: `GET /alerts`

**Method**: Select "Try it out" button in Swagger UI

**Execute**: Click "Execute" button

**Expected Response**:
- **HTTP Status**: 200 OK ✅
- **Response Body**:
```json
[
  {
    "device_id": "RTR-101",
    "alert_type": "offline",
    "message": "Device RTR-101 changed status from online to offline",
    "timestamp": "2026-12-04T04:04:24.745338+00:00"
  }
]
```

**What to Verify**:
- Status code is 200
- **Exactly ONE alert** is in the response array ✅
- Alert type is "offline"
- Alert message mentions the status transition
- Alert has timestamp

---

### 4. Repeat Status Update (Stay Offline)

**Endpoint**: `PATCH /devices/{device_id}/status`

**Method**: Select "Try it out" button in Swagger UI

**Path Parameter**:
- **device_id**: Enter `RTR-101` (same device)

**Request Body** (Paste this JSON):
```json
{
  "status": "offline"
}
```

**Execute**: Click "Execute" button

**Expected Response**:
- **HTTP Status**: 200 OK ✅
- **Response Body**: Device with status "offline"

**What to Verify**:
- Status code is 200
- Device remains offline
- This is NOT a transition (already offline)

---

### 5. Check Alerts Again

**Endpoint**: `GET /alerts`

**Method**: Select "Try it out" button in Swagger UI

**Execute**: Click "Execute" button

**Expected Response**:
- **HTTP Status**: 200 OK ✅
- **Response Body**:
```json
[
  {
    "device_id": "RTR-101",
    "alert_type": "offline",
    "message": "Device RTR-101 changed status from online to offline",
    "timestamp": "2026-12-04T04:04:24.745338+00:00"
  }
]
```

**What to Verify**:
- Status code is 200
- **Alert count is STILL 1** (not 2) ✅ **THIS IS THE KEY VERIFICATION**
- Same alert as before (no duplicate)
- Timestamp unchanged

---

### 6. Try Registering Duplicate (Optional)

**Endpoint**: `POST /devices`

**Method**: Select "Try it out" button in Swagger UI

**Request Body** (Paste this JSON - same as Step 1):
```json
{
  "device_id": "RTR-101",
  "device_type": "router",
  "ipv4_address": "192.168.1.1"
}
```

**Execute**: Click "Execute" button

**Expected Response**:
- **HTTP Status**: 409 Conflict ✅
- **Response Body**:
```json
{
  "detail": "Device RTR-101 already exists"
}
```

**What to Verify**:
- Status code is 409 Conflict
- Cannot re-register same device_id
- Error message is clear

---

## Alternative: Using Curl Commands

If you prefer command-line testing instead of Swagger UI:

### Register Device
```bash
curl -X POST http://127.0.0.1:8000/devices \
  -H "Content-Type: application/json" \
  -d '{
    "device_id": "RTR-101",
    "device_type": "router",
    "ipv4_address": "192.168.1.1"
  }'
```

### Update to Offline
```bash
curl -X PATCH http://127.0.0.1:8000/devices/RTR-101/status \
  -H "Content-Type: application/json" \
  -d '{"status": "offline"}'
```

### Check Alerts
```bash
curl http://127.0.0.1:8000/alerts
```

### Update Again (Duplicate)
```bash
curl -X PATCH http://127.0.0.1:8000/devices/RTR-101/status \
  -H "Content-Type: application/json" \
  -d '{"status": "offline"}'
```

### Check Alerts Again
```bash
curl http://127.0.0.1:8000/alerts
```

---

## Key Success Criteria ✅

| Criterion | Expected | Actual |
|-----------|----------|--------|
| POST /devices returns 201 | Yes | ✅ |
| New device status is "online" | Yes | ✅ |
| PATCH to offline returns 200 | Yes | ✅ |
| First offline update creates alert | Yes | ✅ |
| Alert count after first update | 1 | ✅ |
| Second offline update returns 200 | Yes | ✅ |
| Alert count after second update | 1 (unchanged) | ✅ |
| Duplicate registration returns 409 | Yes | ✅ |
| All 6 endpoints accessible | Yes | ✅ |
| OpenAPI schema generated | Yes | ✅ |
| Swagger UI displays all endpoints | Yes | ✅ |

---

## Clean Walkthrough (Fresh Start)

If you need a clean walkthrough (no existing data):

1. **Stop the server** (Ctrl+C)
2. **Restart the server**:
   ```bash
   uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
   ```
3. In-memory data is cleared on restart
4. Follow the steps above

**Note**: Data is cleared on every server restart. For clean testing, use different device IDs (RTR-101, RTR-102, etc.) or restart the server.

---

## Submission Evidence Checklist

For final submission, capture:

- [ ] Screenshot 1: Swagger UI showing all 6 endpoints
- [ ] Screenshot 2: POST /devices successful registration (HTTP 201)
- [ ] Screenshot 3: PATCH /devices/{device_id}/status successful update (HTTP 200)
- [ ] Screenshot 4: GET /alerts showing exactly 1 alert after first update
- [ ] Screenshot 5: GET /alerts showing alert count still 1 after second update
- [ ] Screenshot 6: Pytest output showing all 11 tests passing

---

## Summary

The NetPulse API successfully demonstrates:

1. ✅ Device registration with validation
2. ✅ Status transition detection
3. ✅ Alert generation for specific transitions
4. ✅ Alert deduplication
5. ✅ Proper HTTP status codes
6. ✅ RESTful API design
7. ✅ Complete documentation (Swagger/OpenAPI)
8. ✅ Comprehensive testing

**All requirements met. Ready for submission.**

# Capstone 5 Quick Start Guide

## 🚀 Get Started in 3 Minutes

### Step 1: Seed Demo Devices (Optional)

```bash
python3 scripts/seed_devices.py
```

Output:
```
Seeding NetPulse demo devices...
  INSERT: Cisco-Core-Router-01 (online)
  INSERT: Branch-Router-02 (offline)
  ... (15 devices total)
Seed complete: 15 inserted, 0 skipped
```

### Step 2: Start the Backend

```bash
python3 -m uvicorn app.main:app --reload
```

Backend running at: `http://127.0.0.1:8000`

### Step 3: Open the Dashboard

```bash
open frontend/index.html
```

**Or use a local server (if needed for CORS):**
```bash
cd frontend
python3 -m http.server 8080
# Then visit http://localhost:8080
```

---

## 📊 Dashboard Features

### Summary Cards
- **Total Devices**: 15
- **Online**: 11 (green badge)
- **Offline**: 4 (red badge)

### Device Table
Shows all devices with:
- Device ID
- Name
- Type (router/switch/server)
- IP Address
- Status (online/offline)

### Filtering & Search
- **Status Filter**: Select All/Online/Offline
- **Type Filter**: Select All/Router/Switch/Server
- **Search Box**: Search by name or ID (case-insensitive)
- **Reset Button**: Clear all filters

### Pagination
- 10 devices per page
- Navigate with Previous/Next buttons
- Shows "Page X of Y" indicator

---

## 🧪 Test the API

### Get All Devices
```bash
curl http://127.0.0.1:8000/devices
```

### Filter by Status
```bash
curl http://127.0.0.1:8000/devices?status=offline
# Returns: 4 offline devices
```

### Filter by Type
```bash
curl http://127.0.0.1:8000/devices?device_type=router
# Returns: 5 routers
```

### Search
```bash
curl http://127.0.0.1:8000/devices?search=Server
# Returns: 5 servers
```

### Paginate
```bash
curl http://127.0.0.1:8000/devices?limit=5&offset=0
# Returns: First 5 devices

curl http://127.0.0.1:8000/devices?limit=5&offset=5
# Returns: Next 5 devices
```

### Error Handling
```bash
curl http://127.0.0.1:8000/devices?limit=0
# Returns: HTTP 422 (invalid limit)

curl http://127.0.0.1:8000/devices?offset=-1
# Returns: HTTP 422 (invalid offset)
```

---

## ✅ Verify Installation

### Run Tests
```bash
python3 -m pytest tests/ -v
# Should show: 26 passed
```

### Check Database
```bash
python3 -c "
from app.database import SessionLocal, DeviceORM
session = SessionLocal()
count = session.query(DeviceORM).count()
print(f'Devices in database: {count}')
session.close()
"
# Should output: Devices in database: 15
```

### Test API Response
```bash
curl -s http://127.0.0.1:8000/devices | python3 -m json.tool | head -20
```

Expected output: JSON array with 15 devices

---

## 📁 Project Structure

```
.
├── app/
│   ├── main.py           # FastAPI application
│   ├── routes.py         # API endpoints
│   ├── models.py         # Pydantic models
│   ├── database.py       # SQLAlchemy models
│   └── sql_repository.py # Data access layer
│
├── frontend/
│   ├── index.html        # Dashboard (open in browser)
│   └── README.md         # Frontend documentation
│
├── scripts/
│   └── seed_devices.py   # Demo data seeding
│
├── tests/
│   ├── test_sqlite_persistence.py
│   └── test_structured_logging.py
│
├── requirements.txt      # Python dependencies
├── CAPSTONE_5_SUMMARY.md # Detailed implementation notes
└── CAPSTONE_5_QUICKSTART.md (this file)
```

---

## 🎨 Dashboard Screenshots

### Landing Page
- Purple gradient background
- 3 summary cards (Total, Online, Offline)
- Full device inventory table
- Filter dropdowns and search box

### Status Filter
- Select "Offline" → Shows 4 devices
- Select "Online" → Shows 11 devices

### Device Type Filter
- Select "Router" → Shows 5 devices
- Select "Switch" → Shows 5 devices
- Select "Server" → Shows 5 devices

### Search
- Type "Server" → Finds all 5 server devices
- Type "CISCO" → Finds CISCO-CORE-01

### Pagination
- Page 1: Shows devices 1-10
- Page 2: Shows devices 11-15 (5 devices)
- Previous/Next buttons work correctly

---

## 🔧 Configuration

### Change Backend URL
Edit `frontend/index.html` line 13:
```javascript
const API_URL = 'http://your-backend-url:8000';
```

### Change Page Size
Edit `frontend/index.html` line 14:
```javascript
const pageSize = 10; // Change to your preferred size
```

### Change Server Port
Instead of default 8000:
```bash
python3 -m uvicorn app.main:app --port 9000 --reload
```

---

## 🐛 Troubleshooting

### "Failed to load devices"
- Ensure backend is running: `python3 -m uvicorn app.main:app --reload`
- Check if running on port 8000
- Open browser console (F12) for detailed errors

### Empty table
- Run seed script: `python3 scripts/seed_devices.py`
- Or check database: `python3 -c "from app.database import SessionLocal, DeviceORM; print(SessionLocal().query(DeviceORM).count())"`

### Filters not working
- Refresh page (Ctrl+R or Cmd+R)
- Check browser console for errors
- Try Reset button

### Tests failing
- Ensure all dependencies installed: `pip install -r requirements.txt`
- Check Python version: 3.8+
- Delete `__pycache__` folders and try again

---

## 📚 Additional Resources

- **Backend API Docs**: http://127.0.0.1:8000/docs (Swagger UI)
- **Alternative API Docs**: http://127.0.0.1:8000/redoc (ReDoc)
- **Frontend README**: See `frontend/README.md`
- **Full Implementation Details**: See `CAPSTONE_5_SUMMARY.md`

---

## ✨ What's New in Capstone 5

### Backend
✅ Advanced GET /devices filtering and pagination
✅ Query parameter validation with HTTP 422 errors
✅ Support for status, device_type, search, limit, offset
✅ Proper error handling and logging

### Frontend
✅ Responsive HTML/CSS/JS dashboard
✅ Real-time filtering and search
✅ Pagination with smart button states
✅ Status and type badges with color coding
✅ Mobile-friendly design

### Database
✅ 15 demo devices with realistic data
✅ Mix of routers, switches, and servers
✅ Online and offline statuses
✅ Idempotent seeding script

---

## 🎯 Next Steps

After verifying everything works:

1. **Explore the API**: Try different filter combinations
2. **Test the Dashboard**: Use all filters and search features
3. **Review the Code**: Check implementation in key files
4. **Run the Tests**: Verify all 26 tests pass
5. **Read the Documentation**: See CAPSTONE_5_SUMMARY.md for details

---

## 📞 Support

For issues:
- Check browser console (F12)
- Review error messages carefully
- See CAPSTONE_5_SUMMARY.md for detailed architecture
- Review individual file READMEs for specific components

---

**Status**: ✅ Ready to use - All 26 tests passing
**Devices**: 15 (11 online, 4 offline)
**Features**: Filtering, Pagination, Search, Responsive UI

Happy monitoring! 🚀

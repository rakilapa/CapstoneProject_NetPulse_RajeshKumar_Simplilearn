# NetPulse Frontend Dashboard

A responsive web dashboard for the NetPulse network monitoring system built with vanilla HTML, CSS, and JavaScript.

## Features

- **Device Summary**: Real-time counts of total, online, and offline devices
- **Device Inventory Table**: Sortable table with device details (ID, Name, Type, IP, Status)
- **Advanced Filtering**:
  - Filter by device status (Online/Offline)
  - Filter by device type (Router/Switch/Server)
  - Search by device name or ID (case-insensitive)
- **Pagination**: Navigate through large device lists (10 devices per page)
- **Responsive Design**: Works seamlessly on desktop, tablet, and mobile devices
- **Status Badges**: Color-coded status indicators (green for online, red for offline)
- **Device Type Badges**: Visual indicators for device types

## Getting Started

### Prerequisites

- Backend API running at `http://127.0.0.1:8000`
- Modern web browser (Chrome, Firefox, Safari, Edge)

### Opening the Dashboard

Simply open `index.html` in your web browser:

```bash
# Option 1: Direct file open
open index.html

# Option 2: Using Python HTTP server (if you need CORS resolution)
cd frontend
python3 -m http.server 8080
# Then navigate to http://localhost:8080
```

## API Integration

The dashboard communicates with the FastAPI backend at:
- **Base URL**: `http://127.0.0.1:8000`
- **Endpoint**: `GET /devices`

### Query Parameters

- `status`: Filter by device status ('online' or 'offline')
- `device_type`: Filter by device type ('router', 'switch', or 'server')
- `search`: Search term for device name or ID
- `limit`: Maximum results per request (1-100, default: all)
- `offset`: Number of records to skip for pagination

### Response Format

```json
[
  {
    "device_id": "CISCO-CORE-01",
    "name": "Cisco-Core-Router-01",
    "device_type": "router",
    "ipv4_address": "192.168.60.11",
    "status": "online"
  },
  ...
]
```

## Features in Detail

### Summary Cards
Displays three key metrics:
- **Total Devices**: Count of all registered devices
- **Online Devices**: Count of devices with status "online"
- **Offline Devices**: Count of devices with status "offline"

### Filtering

#### Status Filter
Select to show only devices with a specific status:
- All Status (default)
- Online
- Offline

#### Type Filter
Select to show only devices of a specific type:
- All Types (default)
- Router
- Switch
- Server

#### Search Box
Type to search for devices by:
- Device ID (e.g., "CISCO-CORE-01")
- Device Name (e.g., "Cisco-Core-Router-01")

Searches are case-insensitive and match anywhere in the device ID or name.

### Reset Button
Clears all active filters and shows all devices.

### Pagination
- Automatically appears when results exceed 10 devices per page
- Navigate between pages with Previous/Next buttons
- Current page indicator shows "Page X of Y"
- Previous button is disabled on the first page
- Next button is disabled on the last page

## Technical Details

### Technologies Used

- **HTML5**: Semantic markup and structure
- **CSS3**: Modern styling with CSS Grid and Flexbox
- **JavaScript (ES6+)**: Vanilla JavaScript (no frameworks)
- **Fetch API**: For HTTP requests to the backend

### File Structure

```
frontend/
├── index.html          # Complete dashboard in a single file
└── README.md          # This documentation
```

### CSS Architecture

The dashboard uses a modern CSS architecture:
- **CSS Grid**: For layout (summary cards)
- **Flexbox**: For component alignment
- **CSS Variables**: For consistent styling (optional enhancement)
- **Media Queries**: For responsive design
- **Gradient Background**: Visual appeal with purple gradient

### JavaScript Organization

The script is organized into logical sections:
- **Configuration**: API URL and constants
- **Data Management**: Device fetching and filtering
- **Display Functions**: Rendering table and summary
- **Event Handlers**: Filter changes and pagination
- **Utility Functions**: HTML escaping, state management

## Customization

### Changing the Backend URL

Edit line 13 in `index.html`:
```javascript
const API_URL = 'http://127.0.0.1:8000';
```

### Changing Page Size

Edit line 14 in `index.html`:
```javascript
const pageSize = 10; // Change to desired number
```

### Styling

Customize colors by modifying CSS variables or the stylesheet:
- Primary color: `#667eea` (gradient start)
- Secondary color: `#764ba2` (gradient end)
- Online status color: `#22c55e` (green)
- Offline status color: `#ef4444` (red)

## Error Handling

The dashboard gracefully handles errors:
- **Network Failures**: Displays user-friendly error message
- **Empty Results**: Shows "No devices found" message
- **Invalid Filters**: Automatically resets to show all devices

## Browser Compatibility

Tested and working on:
- Chrome/Chromium 90+
- Firefox 88+
- Safari 14+
- Edge 90+

Requires JavaScript ES6 support and CSS Grid/Flexbox support.

## Performance

- **Single File**: No build process or external dependencies
- **Lazy Loading**: Devices loaded on-demand from API
- **Client-Side Filtering**: Fast search and filter operations
- **Pagination**: Prevents loading all devices at once

## Future Enhancements

Possible improvements for future versions:
- Real-time WebSocket updates
- Device detail modal/page
- Bulk device operations
- Export device list (CSV/JSON)
- Dark/Light theme toggle
- Device charts and statistics
- Alert notifications
- Advanced sorting options

## Troubleshooting

### Dashboard shows "Failed to load devices"

1. Ensure backend is running at `http://127.0.0.1:8000`
2. Check browser console for CORS or network errors
3. Verify backend has devices in the database
4. Try refreshing the page

### Filters not working

1. Ensure you're using the correct filter values
2. Try clicking Reset to clear filters
3. Check browser console for JavaScript errors

### Empty table with "No devices found"

1. Run the seed script to populate demo data: `python3 scripts/seed_devices.py`
2. Verify backend /devices endpoint returns data
3. Check API response format matches expected schema

## Support

For issues with:
- **Backend API**: See backend README.md
- **Database**: See database documentation
- **Frontend bugs**: Check browser console and verify backend connectivity

## License

Part of NetPulse Capstone Project

# NetPulse Capstone 8 — Django Fundamentals & Admin

This is an independent Django application for the NetPulse network-monitoring scenario. It does not import the earlier FastAPI/React code or use its SQLite database. Its database is `Capstone8/db.sqlite3`.

## Setup

Use Python 3.12 or newer. From the `Capstone8` directory:

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

On Linux or macOS, activate the environment with:

```bash
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Database and checks

Run these commands from `Capstone8` after activating the environment:

```bash
python manage.py check
python manage.py makemigrations
python manage.py migrate
python manage.py makemigrations --check --dry-run
python manage.py showmigrations devices
python manage.py test devices
```

The project is `netpulse_django`; `devices` is its Django app. The `Device` model has a unique device ID, name, type, IP address, online/offline status (default Online), location and creation timestamp. Django migrations define the independent SQLite schema. Django Admin provides create, read, update and delete operations, with search by device ID/name/IP and filters by type/status.

Create your own administrator interactively; do not put credentials in source files:

```bash
python manage.py createsuperuser
```

Start the application on the verified local development port:

```bash
python manage.py runserver 127.0.0.1:8085
```

Open the dashboard at <http://127.0.0.1:8085/>, inventory at <http://127.0.0.1:8085/devices/>, and Admin at <http://127.0.0.1:8085/admin/>.

## Dashboard and MTV request flow

The dashboard obtains total devices, online devices, offline devices and distinct locations from Django ORM queries. Inventory searches device name, ID, IP address or location and can be filtered by device type and status. Filters use GET parameters and do not update records. The Add Device links use Django URL reversing to open the Admin add form.

MTV flow: browser request → URL route → view → model/ORM → SQLite → template → browser response.

## Seed data and ORM examples

Seed 15 predefined sample devices without overwriting existing records:

```bash
python manage.py seed_devices
python manage.py seed_devices
```

On an otherwise empty database, the first run creates 15 devices (5 Routers, 5 Switches and 5 Servers), with 11 Online, 4 Offline and 5 locations. The second run creates 0 and reports 15 existing records. Existing rows with matching device IDs are kept unchanged; current dashboard totals reflect all records in the database.

Try these ORM queries in the Django shell:

```python
from devices.models import Device
Device.objects.all()
Device.objects.count()
Device.objects.filter(status="Online")
Device.objects.filter(device_type="Router")
Device.objects.filter(location="Chennai")
Device.objects.filter(device_name__icontains="core")
```

ORM methods map to SQL concepts: `all()` selects rows, `count()` counts them, `filter()` adds predicates (such as `WHERE`), and `icontains` performs a case-insensitive substring match.

## Screenshot checklist

- Admin Devices list showing Add and Change actions.
- Dashboard showing 15 total, 11 online, 4 offline and 5 locations on a fresh seeded database.
- Inventory search and type/status filter results; verify the Add Device link opens the Admin form.
- First and second `seed_devices` output and passing `python manage.py test devices` results.

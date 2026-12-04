# NetPulse

NetPulse is a network device inventory and monitoring learning project. The
integrated application lets users view routers, switches, servers, and alerts;
administrators can register devices and update their status. Device probes are
simulated, not real network checks.

**Capstones 1–7 and 9** build on the same FastAPI and React application.
**Capstone 8** is a separate Django application in [`Capstone8/`](./Capstone8/)
with its own SQLite database; it does not depend on the integrated application.

## Development progression

| Capstone | Contribution |
| --- | --- |
| 1 | Layered FastAPI device API, in-memory repository, and offline-transition alerts. |
| 2 | Python service logic, device summaries, error handling, and simulated asynchronous probes. |
| 3 | SQLAlchemy and SQLite persistence for devices and alerts. |
| 4 | Structured logging, request IDs, and sensitive-field redaction. |
| 5 | Device-list query options, demo devices, and a React inventory dashboard. |
| 6 | Device registration form and server-backed search and filters. |
| 7 | SQLite device and alert analytics, dashboard visualizations, and demo alerts. |
| 8 | Independent Django device inventory, Admin, templates, and seed data. |
| 9 | Argon2 password hashing, JWT authentication, role-based access, and secure frontend login. |

## Technology stack

| Area | Technologies |
| --- | --- |
| Integrated backend | Python, FastAPI, Pydantic, Uvicorn |
| Data and observability | SQLAlchemy, SQLite, structlog |
| Security | Argon2, PyJWT, python-dotenv |
| Integrated frontend | React, TypeScript, Vite, npm |
| Testing | pytest, pytest-asyncio, HTTPX |
| Independent Capstone 8 | Django, Django ORM, SQLite, server-rendered templates, CSS |

## Architecture and structure

The React dashboard calls the FastAPI routes through the Vite development
proxy. Routes use authentication dependencies and the service layer; the
service uses a repository to read and write SQLite data. The original in-memory
repository remains available for the earlier exercises and tests.

```text
Browser → React/Vite → FastAPI routes → service → SQLAlchemy repository → SQLite
                           ↳ authentication and role checks
```

```text
.
├── app/                    # API, models, services, repositories, authentication
├── frontend/               # React dashboard and Vite configuration
├── scripts/                # Demo device, alert, and user seed commands
├── tests/                  # API, persistence, logging, analytics, and auth tests
├── test_service.py         # Service-layer tests
├── examples/               # Async probe and SQLite examples
├── Capstone8/              # Independent Django project and its own README
├── .env.example            # Local configuration template
├── requirements.txt        # Integrated backend and test dependencies
└── SECURITY_ASSESSMENT.md  # Security controls and limitations
```

The integrated application creates `netpulse.db` in the project root. Django
uses `Capstone8/db.sqlite3` instead. Neither database is shared between the
projects.

## Integrated application: setup

### Prerequisites

- Python 3.12, including `venv` and pip.
- Node.js compatible with Vite 7 (Node.js 20.19+ or 22.12+) and npm.
- Git.

Commands below use Linux/macOS shell syntax and run from the project root unless
otherwise stated.

```bash
git clone https://github.com/rakilapa/CapstoneProject_Netpulse_Simplilearn_Rajesh.git
cd CapstoneProject_Netpulse_Simplilearn_Rajesh

python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt

cd frontend
npm ci
cd ..
```

On Windows PowerShell, activate the Python environment with
`.\.venv\Scripts\Activate.ps1` instead of `source .venv/bin/activate`.

### Configure and seed demo accounts

Copy the example configuration once, then edit `.env` locally:

```bash
cp .env.example .env
```

Set `JWT_SECRET_KEY` to a random secret of at least 32 characters and choose
separate `DEMO_ADMIN_PASSWORD` and `DEMO_VIEWER_PASSWORD` values of at least
12 characters each. For example, generate a signing key locally with
`openssl rand -hex 32`. Keep the default `CORS_ORIGINS` for the local frontend.
Never commit `.env` or share its values.

Create the accounts from the project root with the virtual environment active:

```bash
python -m scripts.seed_users
```

This creates missing `admin` and `viewer` accounts. Re-running it skips
existing accounts; it does **not** change their passwords or roles. If the
signing key is absent or left as the template placeholder, the backend
generates an ephemeral key and tokens become invalid after a restart.

### Optional demo inventory and alerts

The application can run with an empty inventory. To add the sample data:

```bash
python scripts/seed_devices.py
python scripts/seed_demo_alerts.py
```

The device script adds up to 15 demo devices and skips existing matches. The
alert script requires the demo devices and adds four marked alerts. Both
scripts skip existing demo records; back up an existing `netpulse.db` before
seeding. To remove only the marked demo alerts, run
`python scripts/seed_demo_alerts.py --cleanup`.

## Run and use the integrated application

Open two terminals. In **terminal 1**, from the project root:

```bash
source .venv/bin/activate
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8001
```

In **terminal 2**, from the project root:

```bash
cd frontend
npm run dev -- --host 127.0.0.1 --port 5173
```

Open the dashboard at <http://localhost:5173/>. Sign in as `admin` or `viewer`
using the corresponding password configured in `.env`. The token is held in
memory only, so refreshing the browser requires signing in again. Admins can
add devices and change status; viewers have read-only access. An alert is
recorded when a device changes from online to offline.

FastAPI's interactive documentation is at <http://127.0.0.1:8001/docs>. Log in
using `POST /auth/login` and use the returned bearer token to authorize
protected requests in Swagger.

| API route | Access | Purpose |
| --- | --- | --- |
| `GET /health`, `POST /auth/login` | Public | Health check and sign-in |
| `GET /auth/me` | Admin or viewer | Current user profile |
| `GET /devices`, `/devices/summary`, `/devices/{device_id}`, `/devices/{device_id}/probe` | Admin or viewer | Inventory, summaries, and simulated probe |
| `GET /alerts`, `GET /analytics/devices` | Admin or viewer | Alerts and device/alert analytics |
| `POST /devices`, `PATCH /devices/{device_id}/status` | Admin only | Register a device or update its status |

`GET /devices` supports `search`, `status`, `device_type`, `limit`, and
`offset` query parameters. The dashboard displays fleet counts, inventory
filters, device-type distribution, repeated-alert devices, and latest alerts.

The application is intended for local learning: HTTPS, production secret
management, MFA, token revocation, password reset, and production rate limiting
are not provided. See [SECURITY_ASSESSMENT.md](./SECURITY_ASSESSMENT.md).

## Application Screenshots

### Sign in

Authenticate to access the NetPulse dashboard.

![NetPulse sign-in screen](./netpulse-login.png)

### Dashboard and analytics

View fleet status, device analytics, and recent alerts.

![NetPulse administrator dashboard](./netpulse-admin-dashboard.png)

### Device inventory

Search and filter the inventory to find devices and view their status.

![NetPulse filtered device inventory](./netpulse-device-inventory.png)

### Add a device

Administrators can register a device using the device management form.

![NetPulse add device form](./netpulse-add-device.png)

## Independent Capstone 8

From the project root, set up and run the standalone Django application in a
separate environment:

```bash
cd Capstone8
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py seed_devices
python manage.py createsuperuser
python manage.py runserver 127.0.0.1:8085
```

Create the Django administrator interactively; do not put credentials in
source files. Visit <http://127.0.0.1:8085/> for the dashboard,
<http://127.0.0.1:8085/devices/> for inventory, and
<http://127.0.0.1:8085/admin/> for Admin. For details and Windows setup, see
[Capstone8/README.md](./Capstone8/README.md).

## Testing

From the project root with the integrated Python environment active:

```bash
python -m pytest -q
```

To type-check and build the React frontend:

```bash
cd frontend
npm run build
```

To check and test the independent Django application, activate its own virtual
environment and run:

```bash
cd Capstone8
source .venv/bin/activate
python manage.py check
python manage.py test
```

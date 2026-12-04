# NetPulse Capstone 9 Security Assessment

## Scope and baseline

Reviewed the existing FastAPI, SQLAlchemy/SQLite, React/Vite, configuration,
logging, and test code. The baseline was 62 passing backend tests and a
successful frontend production build. The separate `Capstone8/` Django project
and database are outside this assessment and were not modified.

The confirmed baseline gap was missing authentication and authorization on
device, alert, and analytics routes, including device registration and status
updates. The documented loopback-only run command reduced exposure in the
local lab, but was not an authorization control.

## Control review

| Area | Finding | Current control / verification |
|---|---|---|
| Authentication | Confirmed baseline issue; addressed | Argon2 password hashes; short-lived HS256 bearer tokens; required subject, issued-at, and expiry claims; active account lookup on every protected request. |
| Authorization | Confirmed baseline issue; addressed | Authenticated users can read inventory, alerts, analytics, summaries, and probe results. Admin-only dependencies protect registration and status updates; role is read from the database, not trusted from token claims. |
| Validation | Protected and tightened | Pydantic request schemas validate types and lengths; device text is trimmed and IPv4 is parsed by `ipaddress`; validation responses omit submitted input values. |
| SQL queries | Protected | SQLAlchemy ORM queries and filters use bound parameters; existing search filters remain ORM-based. |
| XSS | Protected in reviewed frontend | React renders device and alert values as text; no unsafe HTML rendering was found. |
| Error handling | Protected and tightened | Invalid login/token responses are generic; validation errors omit raw values; password hashes and credentials are not returned by the profile schema. |
| Secrets | Protected for local development | Signing key is read from ignored `.env`; a cryptographically random ephemeral key is generated if absent. Demo passwords are required from local environment variables and are never stored in source or seed output. |
| Logging | Protected and tightened | Authentication data is not logged; structured logging redacts password, password-hash, token, authorization, secret, and cookie fields. |
| CORS | Restricted | Only configured local frontend origins (`localhost:5173` and `127.0.0.1:5173` by default) and required methods/headers are allowed. |
| Security headers | Added | Responses include `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, and `Referrer-Policy: strict-origin-when-cross-origin`. |

## Authentication and authorization checks

The isolated authentication suite verifies valid and invalid login, malformed
hashes, missing/expired/tampered tokens, deleted/inactive accounts, safe
profiles, viewer reads and forbidden writes, administrator writes, validation
redaction, CORS, security headers, and idempotent demo-user seeding. Both the
backend suite and frontend TypeScript/build checks must pass before release.

## Local-lab limitations

This capstone is a local HTTP learning application. It has no refresh tokens,
token revocation, MFA, password reset, or production rate limiting. Use HTTPS,
managed signing secrets, appropriate account lifecycle controls, and
deployment-specific CORS/security settings before any production exposure.

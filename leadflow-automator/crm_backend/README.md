# LeadFlow CRM API

A multi-tenant CRM application for the LeadFlow project. The current server-backed browser workspace lives in `static/` and is served by FastAPI at `/`. The earlier `../crm.html` file remains a standalone localStorage-only prototype and is not the database-backed interface.

## Stack

- FastAPI API with OpenAPI docs in development.
- PostgreSQL with SQLAlchemy 2 and Alembic migrations.
- Argon2 password hashes and signed, short-lived JWT access tokens.
- Organization/workspace membership with admin, manager, sales and viewer roles.
- Companies, contacts, deals, tasks and customer activity timelines.
- Explainable lead scoring based on business context and recent CRM engagement.
- Stage-weighted sales forecast and CRM-only financial aggregates.
- Optional Google OAuth integration restricted to Gmail read-only metadata.

## Run locally on Windows 11

The PowerShell error saying the repository folder does not exist means it has not been cloned at that path yet. Start from any PowerShell directory and clone the CRM feature branch into a known location:

~~~powershell
$repoHome = Join-Path $env:USERPROFILE "Documents\GitHub"
New-Item -ItemType Directory -Force -Path $repoHome | Out-Null
$repoPath = Join-Path $repoHome "sanju-mini-project-lab"

git clone --branch feat/hubspot-inspired-crm --single-branch https://github.com/sanjayselvam-alt/sanju-mini-project-lab.git $repoPath

Set-Location (Join-Path $repoPath "leadflow-automator\crm_backend")
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\start-crm.ps1
~~~

The setup script creates a local .env with cryptographically random PostgreSQL/JWT secrets when none exists, checks that Docker Desktop is running, validates Compose, builds the containers, applies Alembic migrations, checks the API readiness endpoint and opens the app.

Do not copy .env.example directly to .env. It is only a placeholder template. Do not commit or share the generated .env.

The app and API are served together at http://localhost:8000. Swagger docs are at http://localhost:8000/docs in development. PostgreSQL is exposed on localhost:5433 for local tools; the API connects to the database over the private Compose network. Liveness and database readiness endpoints are /health/live and /health/ready.

To stop local services, run docker compose down from the crm_backend directory. This keeps the named database volume. Do not use docker compose down -v unless you intentionally want to delete the local CRM database volume.

## First account

Create an organization and its admin user:

```powershell
$body = @{
  organization_name = "My Sales Workspace"
  full_name = "CRM Admin"
  email = "admin@example.test"
  password = "change-this-to-a-long-unique-password"
} | ConvertTo-Json

$token = Invoke-RestMethod -Method Post -Uri http://localhost:8000/api/v1/auth/register -ContentType "application/json" -Body $body
$headers = @{ Authorization = "Bearer $($token.access_token)" }
Invoke-RestMethod -Uri http://localhost:8000/api/v1/auth/me -Headers $headers
```

A user account is global to this installation and workspace membership determines what tenant data the token can access. An admin can add an already-registered user to the workspace with `POST /api/v1/team/members`. Email invitations and account verification are not implemented yet.

## Main API routes

| Area | Routes |
|---|---|
| Identity | `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `GET /api/v1/auth/me` |
| Team | GET/POST /api/v1/team/members, PATCH/DELETE /api/v1/team/members/{user_id} |
| Companies | GET/POST /api/v1/companies, PATCH/DELETE /api/v1/companies/{id} |
| Contacts | GET/POST /api/v1/contacts, PATCH/DELETE /api/v1/contacts/{id}, GET /api/v1/contacts/{id}/timeline |
| Activities | `POST /api/v1/activities` |
| Deals | GET/POST /api/v1/deals, PATCH/DELETE /api/v1/deals/{id} |
| Tasks | GET/POST /api/v1/tasks, PATCH /api/v1/tasks/{id}, PATCH /api/v1/tasks/{id}/complete, DELETE /api/v1/tasks/{id} |
| Sales | `GET /api/v1/analytics/forecast`, `GET /api/v1/analytics/lead-scoring` |
| Dashboard | GET /api/v1/analytics/dashboard |
| Audit | GET /api/v1/audit/events |
| Financials | GET /api/v1/analytics/financial |
| Gmail | `GET /api/v1/integrations/gmail/status`, `GET /api/v1/integrations/gmail/connect`, `GET /api/v1/integrations/gmail/messages` |

All CRM queries are scoped to the organization claim in the access token and the user's current membership. Cross-workspace foreign keys are rejected. Viewers can read; sales, managers and admins can create CRM records; only admins can add existing users to the workspace.

## Gmail OAuth setup (optional)

The integration asks only for `https://www.googleapis.com/auth/gmail.readonly`. It can retrieve message metadata and snippets; it does not send, modify, archive or delete email. Configure a Google OAuth web client and the exact redirect URI in Google Cloud Console, then set these environment variables:

- `GOOGLE_CLIENT_ID`
- `GOOGLE_CLIENT_SECRET`
- `GOOGLE_REDIRECT_URI`
- `GMAIL_TOKEN_ENCRYPTION_KEY`

Generate the encryption key locally:

```powershell
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Keep the key in your deployment secret manager. Losing it means the stored refresh tokens cannot be decrypted; rotating it requires a planned token re-encryption migration. Never paste credentials or tokens into GitHub issues or source files.

## Lead scoring and financial analytics

Lead scoring is an explainable 0–100 heuristic based on linked company information, industry, recorded lead source, sales qualification and last-30-day CRM activities. It deliberately excludes sensitive personal attributes and personal financial data. It is a prioritization aid, not a credit, suitability or consequential decision score.

Forecasting multiplies each open deal by its configured probability (defaults: New 10%, Qualified 30%, Proposal 65%). Won revenue is reported separately; lost deals are excluded. This is a planning estimate, not guaranteed revenue. To avoid mathematically invalid rollups, a workspace accepts one deal reporting currency.

The financial summary aggregates only deal values stored in this CRM workspace. It does not connect to the separate Bank Marketing Intelligence database, import bank-customer records, or treat historical campaign data as personal financial information. Any future finance adapter must be read-only and aggregate-only.

## Browser workspace

The current UI includes Overview, Contacts, Companies, Deals, Tasks, Team, Gmail and Financials. It supports registration/login, contact/company/deal/task creation, deal-stage updates, customer activity timelines, team membership, Gmail metadata viewing and CRM-only forecasting. It stores the bearer access token in `sessionStorage` for this pre-production SPA prototype. A security-reviewed production rollout must replace this with a backend-for-frontend using Secure, HttpOnly, SameSite cookies and CSRF protection, or another audited token-storage design.

## Tests and migrations

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pytest -q
alembic upgrade head
```

For direct local execution, set `DATABASE_URL` to a PostgreSQL DSN and `JWT_SECRET` to a fresh random value. Docker Compose performs the first Alembic migration before starting Uvicorn.

## Production acceptance checklist — not yet complete

This backend is an implementation foundation and must not be described as production-ready until all items below are completed and evidenced:

1. Integrate the CRM frontend with these API routes and remove browser-only demo storage for real use.
2. Add email verification, secure account recovery, invitations, refresh-token rotation/revocation and login throttling.
3. Review and test tenant isolation with adversarial cross-tenant integration tests and PostgreSQL row-level security where appropriate.
4. Add audit logging for sensitive changes, data-retention/deletion workflows, export controls and a documented privacy notice.
5. Move browser authentication to Secure, HttpOnly, SameSite cookies behind a CSRF-protected backend-for-frontend or document an equivalent reviewed token-storage design.
6. Configure managed PostgreSQL, TLS, private networking, secret manager, backups and restore drills; pin and scan dependencies and container images.
7. Add integration/e2e tests, load tests, observability, alerting and a security review.
8. Complete Google OAuth consent-screen verification and data-use review before connecting a real mailbox.
9. Run acceptance tests, confirm migration/backups and obtain explicit owner approval before merging or deploying.

## Attribution

Built for Sanju's LeadFlow project. Independent CRM software inspired by common CRM workflow patterns; not affiliated with HubSpot and does not use HubSpot proprietary source or branding.

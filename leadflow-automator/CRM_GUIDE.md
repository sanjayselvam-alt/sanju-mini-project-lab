# LeadFlow CRM — implementation guide

## Run the current database-backed app

Use the FastAPI/PostgreSQL application documented in [crm_backend/README.md](crm_backend/README.md).

From a PowerShell terminal:

\`\`\`powershell
cd leadflow-automator/crm_backend
Copy-Item .env.example .env
docker compose up --build -d
docker compose ps
\`\`\`

Open http://localhost:8000 to register a workspace and admin account. The API documentation is available at http://localhost:8000/docs in development mode. PostgreSQL runs on localhost:5433 for local tools; the API connects over the private Compose network.

## Current capabilities

- Multi-workspace user registration and login with organization-scoped API access.
- Roles: admin, manager, sales and viewer. Admins can add an already-registered account to their workspace.
- Companies, contacts, contacts' activity timeline, deals and follow-up tasks.
- Deal stages with stage-weighted sales forecasting and a monthly breakdown.
- Explainable lead scores using CRM business-context and recent engagement signals.
- CRM-only financial aggregates: won revenue, open pipeline and weighted forecast.
- Optional Gmail OAuth integration limited to read-only message metadata/snippets.
- Automated checks for CRM UI syntax, backend unit tests, tenant isolation and PostgreSQL migrations.

## Financial-data separation

Bank Marketing Intelligence remains a separate educational analytics project and database. The CRM financial summary uses only deals entered into that CRM organization. Do not connect or import bank-customer data, bank credentials, personal bank records or the separate Bank Marketing database into this CRM.

## Gmail permission boundary

Gmail uses Google's read-only \`gmail.readonly\` scope. It can display metadata and snippets; it does not send, modify, archive or delete email. OAuth credentials and the Fernet encryption key must be set as server-side secrets. No real mailbox should be connected before Google OAuth consent/data-use review.

## Legacy prototype

The standalone [crm.html](crm.html) page is a localStorage-only UI prototype retained for reference. It is not connected to PostgreSQL and should not be used for real customer data.

## Production readiness

This branch is a pre-production implementation foundation, not a completed HubSpot replacement. Production still requires email verification, password reset, invitations, brute-force/rate-limit protection, secure cookie/session and CSRF design, audit/retention/deletion controls, hardened tenant isolation (including review of PostgreSQL row-level security), dependency/container scanning, observability, production backups and restore drills, load/security testing, Gmail OAuth verification, and explicit owner approval. Do not use real customer or sensitive financial data until those gates pass.

Created for Sanju's LeadFlow project. Independent CRM implementation inspired by common CRM workflows; not affiliated with HubSpot.

# LeadFlow CRM — implementation guide

## Run locally

Open `crm.html` in a modern browser. No package installation or external service is required.

## Included in this prototype

- Sales overview with contact, deal and pipeline metrics.
- Contact list, search, status filter, create/edit/delete and CSV export.
- Deal pipeline with New, Qualified, Proposal, Won and Lost stages.
- Drag-and-drop deal stage changes and a stage selector.
- Follow-up task creation, completion, overdue status and filtering.
- Fictional starter records to make the interface explorable.

## Data and security boundaries

- Records are stored in browser `localStorage`, scoped to the browser profile.
- Clearing site data or changing browser profiles can remove or hide records.
- There is no server-side database, authentication, authorization, encryption-at-rest layer, audit log, backup, multi-user collaboration or tenant isolation yet.
- Do not enter real customer, personal, payment, bank or other sensitive data.
- CSV export is a convenience for the demo, not a secure data-transfer workflow.
- No email, SMS, payment, banking or external CRM actions are performed.
- Bank Marketing Intelligence remains a separate educational analytics application. Any future connection must be read-only, aggregate-only, explicitly configured and must not transfer personal bank/customer records.

## Next engineering milestones

1. Replace localStorage with an authenticated API and PostgreSQL schema.
2. Add tenant isolation, role-based permissions, validation, rate limits and audit events.
3. Add server-side pagination, filtering, migrations, backups and restore tests.
4. Add contact/company relationships, notes, interaction timeline and custom fields.
5. Add workflow rules and reminders with explicit approval before outbound communication.
6. Add integration tests, accessibility checks, dependency scanning and CI.
7. Add a read-only aggregate analytics adapter for the separate Bank Marketing Intelligence demo, with no shared database or secrets.
8. Deploy only after review, passing CI, backup/restore evidence and explicit owner approval.

## Attribution

Created for Sanju's LeadFlow project. This is an independent CRM implementation inspired by common CRM workflows; it does not copy HubSpot's proprietary source code, branding or assets and is not affiliated with HubSpot.

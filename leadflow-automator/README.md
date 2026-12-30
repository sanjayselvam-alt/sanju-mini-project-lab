# LeadFlow — Python Workflow Automator

A local-first Python CLI plus a separate FastAPI/PostgreSQL CRM workspace. The CLI turns a lead-export CSV into due, scheduled, closed and review queues; the CRM backend provides tenant-scoped contacts, companies, deals, tasks, timelines, scoring and forecasting.

## What it automates

- Normalizes email addresses and validates required fields.
- Identifies follow-ups due today or overdue using a reproducible `--as-of` date.
- Separates future follow-ups and closed opportunities.
- Routes incomplete or malformed records to a review queue with a reason.
- Exports four CSV files and a machine-readable `summary.json` report.

**Safety boundary:** The Python CLI remains an offline report generator. The newer CRM runs as a separate FastAPI/PostgreSQL service with organization-scoped APIs and login. It is still pre-production: email verification, password recovery, session hardening, rate limiting, audit/retention controls, external security review and production backup/restore acceptance remain outstanding. Use fictional demo data only until those controls are completed.

## Requirements

- Python 3.10 or newer
- No third-party dependencies

## Quick start

```bash
python leadflow.py sample_leads.csv --output output --as-of 2026-12-18
```

The output folder contains `due.csv`, `scheduled.csv`, `closed.csv`, `review.csv`, and `summary.json`.

## Input format

CSV headers: `lead_id,name,email,status,follow_up_date`. Dates must use `YYYY-MM-DD`. Statuses `won`, `lost`, `closed`, and `converted` are treated as closed.

## Run tests

```bash
python -m unittest discover -s tests -v
```

## Example outcome

With the included sample file and `--as-of 2026-12-18`, the summary is deterministic: one lead is due, one is scheduled, one is closed, and two require review.

## CRM workspace (feature branch)\n\nA HubSpot-inspired, independently implemented CRM prototype is being developed in [`crm.html`](crm.html) on the `feat/hubspot-inspired-crm` branch. It adds a dashboard, contact records, deal stages, follow-up tasks, search, and CSV export. Open `crm.html` directly in a modern browser. Records are stored in browser localStorage for this prototype. It is not affiliated with HubSpot and is not production-ready. Review `CRM_GUIDE.md` for limitations and the next hardening steps.\n\n## Engineering notes

- Standard-library-only implementation (`csv`, `argparse`, `datetime`, `json`, `pathlib`).
- Input files are read-only; the tool writes reports to a separate output directory.
- The `--as-of` option makes date-sensitive behavior testable and repeatable.
- This is a focused portfolio project, not a complete CRM or sales engagement platform.

## Author

Sanju · https://github.com/sanjayselvam-alt

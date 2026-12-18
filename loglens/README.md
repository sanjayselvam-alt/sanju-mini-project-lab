# LogLens — application log analyzer

A dependency-free Python CLI that summarizes common text logs and JSON Lines logs. It counts severity levels, identifies unparsed lines, and surfaces frequent error messages.

## Requirements
- Python 3.10+
- Python standard library only

## Quick start
    python loglens.py sample.log
    python loglens.py sample.log --top 10
    python loglens.py sample.log --json

Supported text examples include 2026-12-18T10:00:00Z ERROR database unavailable and [2026-12-18 10:00:00] WARN: disk almost full. JSONL accepts level / severity and message / msg fields. Blank lines are counted separately from unparsed records.

## Tests
    python -m unittest discover -s tests -v

## Privacy and scope
- Input files are opened read-only; no log data is uploaded or persisted elsewhere.
- The report includes severity counts and frequent error message text; review it before sharing because log messages can contain sensitive data.
- This is an offline summarizer, not a live tail, log shipper, metrics backend, or alerting platform.

## Author
Sanju · https://github.com/sanjayselvam-alt

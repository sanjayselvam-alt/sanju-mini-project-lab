"""LeadFlow: a safe, local-first lead follow-up queue generator."""
from __future__ import annotations

import argparse
import csv
import json
import re
from datetime import date
from pathlib import Path
from typing import Iterable

REQUIRED_COLUMNS = {"lead_id", "name", "email", "status", "follow_up_date"}
CLOSED_STATUSES = {"won", "lost", "closed", "converted"}
OUTPUT_FIELDS = ["lead_id", "name", "email", "status", "follow_up_date", "queue", "days_overdue", "review_reason"]
EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


def normalize_email(value: str) -> str:
    return (value or "").strip().lower()


def classify_leads(rows: Iterable[dict[str, str]], as_of: date) -> dict[str, list[dict[str, str]]]:
    """Classify rows into due, scheduled, closed, and review queues without contacting anyone."""
    queues = {name: [] for name in ("due", "scheduled", "closed", "review")}
    for source in rows:
        row = {key: (value or "").strip() for key, value in source.items() if key is not None}
        normalized = {field: row.get(field, "") for field in REQUIRED_COLUMNS}
        normalized["email"] = normalize_email(normalized["email"])
        normalized["status"] = normalized["status"].lower()
        record = {field: normalized[field] for field in ("lead_id", "name", "email", "status", "follow_up_date")}
        record.update({"queue": "", "days_overdue": "0", "review_reason": ""})

        missing = sorted(field for field, value in normalized.items() if not value)
        if missing:
            record["queue"] = "review"
            record["review_reason"] = "Missing: " + ", ".join(missing)
            queues["review"].append(record)
            continue
        if normalized["status"] in CLOSED_STATUSES:
            record["queue"] = "closed"
            queues["closed"].append(record)
            continue
        if not EMAIL_RE.match(normalized["email"]):
            record["queue"] = "review"
            record["review_reason"] = "Invalid email format"
            queues["review"].append(record)
            continue
        try:
            due_date = date.fromisoformat(normalized["follow_up_date"])
        except ValueError:
            record["queue"] = "review"
            record["review_reason"] = "follow_up_date must use YYYY-MM-DD"
            queues["review"].append(record)
            continue

        if due_date <= as_of:
            record["queue"] = "due"
            record["days_overdue"] = str(max((as_of - due_date).days, 0))
            queues["due"].append(record)
        else:
            record["queue"] = "scheduled"
            queues["scheduled"].append(record)
    return queues


def read_leads(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        headers = set(reader.fieldnames or [])
        missing = sorted(REQUIRED_COLUMNS - headers)
        if missing:
            raise ValueError("Input CSV is missing required columns: " + ", ".join(missing))
        return list(reader)


def write_outputs(queues: dict[str, list[dict[str, str]]], output_dir: Path) -> dict[str, int]:
    output_dir.mkdir(parents=True, exist_ok=True)
    for queue_name, rows in queues.items():
        with (output_dir / f"{queue_name}.csv").open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=OUTPUT_FIELDS)
            writer.writeheader()
            writer.writerows(rows)
    summary = {name: len(rows) for name, rows in queues.items()}
    summary["total"] = sum(summary.values())
    (output_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def run(input_path: Path, output_dir: Path, as_of: date | None = None) -> dict[str, int]:
    rows = read_leads(input_path)
    queues = classify_leads(rows, as_of or date.today())
    return write_outputs(queues, output_dir)


def main() -> int:
    parser = argparse.ArgumentParser(description="Build local lead follow-up queues from a CSV file.")
    parser.add_argument("input", type=Path, help="CSV file with lead_id,name,email,status,follow_up_date columns")
    parser.add_argument("--output", type=Path, default=Path("leadflow-output"), help="Output folder (default: leadflow-output)")
    parser.add_argument("--as-of", type=date.fromisoformat, help="Reference date in YYYY-MM-DD format for repeatable runs")
    args = parser.parse_args()
    try:
        summary = run(args.input, args.output, args.as_of)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(summary, indent=2))
    print(f"\nReports written to: {args.output.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

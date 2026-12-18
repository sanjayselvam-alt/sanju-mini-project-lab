import csv
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from leadflow import classify_leads, read_leads, run


class LeadFlowTests(unittest.TestCase):
    def setUp(self):
        self.rows = [
            {"lead_id": "1", "name": "Asha", "email": " ASHA@EXAMPLE.COM ", "status": "new", "follow_up_date": "2026-12-17"},
            {"lead_id": "2", "name": "Rahul", "email": "rahul@example.com", "status": "contacted", "follow_up_date": "2026-12-22"},
            {"lead_id": "3", "name": "Meera", "email": "meera@example.com", "status": "won", "follow_up_date": "2026-12-10"},
            {"lead_id": "4", "name": "Kiran", "email": "", "status": "new", "follow_up_date": "2026-12-18"},
            {"lead_id": "5", "name": "Dev", "email": "dev@example.com", "status": "new", "follow_up_date": "bad-date"},
        ]

    def test_due_queue_and_overdue_days(self):
        queues = classify_leads(self.rows, date(2026, 12, 18))
        self.assertEqual(queues["due"][0]["days_overdue"], "1")
        self.assertEqual(queues["due"][0]["email"], "asha@example.com")

    def test_future_date_is_scheduled(self):
        queues = classify_leads(self.rows, date(2026, 12, 18))
        self.assertEqual(len(queues["scheduled"]), 1)

    def test_closed_status_is_not_scheduled(self):
        queues = classify_leads(self.rows, date(2026, 12, 18))
        self.assertEqual(len(queues["closed"]), 1)

    def test_missing_email_goes_to_review(self):
        queues = classify_leads(self.rows, date(2026, 12, 18))
        self.assertIn("Missing: email", queues["review"][0]["review_reason"])

    def test_invalid_date_goes_to_review(self):
        queues = classify_leads(self.rows, date(2026, 12, 18))
        self.assertIn("YYYY-MM-DD", queues["review"][1]["review_reason"])

    def test_csv_header_validation(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "bad.csv"
            path.write_text("id,name\n1,Asha\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "missing required columns"):
                read_leads(path)

    def test_run_writes_reports_and_summary(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "leads.csv"
            with source.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=list(self.rows[0]))
                writer.writeheader()
                writer.writerows(self.rows)
            out = root / "out"
            summary = run(source, out, date(2026, 12, 18))
            self.assertEqual(summary["total"], 5)
            self.assertTrue((out / "due.csv").exists())
            self.assertEqual(json.loads((out / "summary.json").read_text())["review"], 2)


if __name__ == "__main__":
    unittest.main()

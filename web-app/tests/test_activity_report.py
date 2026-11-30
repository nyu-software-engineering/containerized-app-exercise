"""Exercise the fields the web and offline activity views display."""

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
import unittest

from scans.activity_report import display_dates, display_time, report_row

SAMPLE = Path(__file__).parent / "fixtures" / "scans_sample.json"


class ActivityReportTests(unittest.TestCase):
    """Exercise native Mongo records and their exported representations."""

    def test_export_and_web_values_share_utc_display(self):
        """A native time, an ISO string and an exported date refer to one instant."""
        local = timezone(timedelta(hours=-4))
        instant = datetime(2026, 6, 2, 9, 15, tzinfo=local)
        for value in (instant, instant.isoformat(), {"$date": instant.isoformat()}):
            with self.subTest(value=value):
                self.assertEqual(display_time(value), "2026-06-02 13:15 UTC")

    def test_missing_and_naive_time(self):
        """PyMongo's default naive datetimes mean UTC."""
        self.assertEqual(display_time(datetime(2026, 6, 1)), "2026-06-01 00:00 UTC")
        self.assertEqual(display_time(None), "Time unavailable")
        self.assertEqual(display_time({}), "Time unavailable")
        self.assertEqual(display_time("unparsed"), "unparsed")

    def test_status_text_and_error_in_sample(self):
        """All three example records can be explained to the user."""
        records = json.loads(SAMPLE.read_text(encoding="utf-8"))
        demo, failed, completed = map(report_row, records)
        self.assertEqual(demo["status"], "Demo")
        self.assertIn("BEST BY", demo["text"])
        self.assertEqual(failed["status"], "Failed")
        self.assertEqual(failed["error"], "Unreadable package")
        self.assertEqual(failed["text"], "No recognized text")
        self.assertEqual(completed["status"], "Completed")
        self.assertEqual(
            [candidate["label"] for candidate in completed["dates"]],
            ["Production or packaging date", "Use by"],
        )

    def test_candidate_projection_preserves_order_and_input(self):
        """Keep usable dates and label unfamiliar types without mutating input."""
        dates = [
            {"date": "2026-12-02", "label": "lot"},
            None,
            {"raw": "partial"},
            {"date": "2026-12-03"},
        ]
        snapshot = json.dumps(dates)
        self.assertEqual(
            display_dates(dates),
            [
                {"date": "2026-12-02", "label": "lot"},
                {"date": "2026-12-03", "label": "Unspecified"},
            ],
        )
        self.assertEqual(json.dumps(dates), snapshot)

    def test_empty_record_has_readable_defaults(self):
        """Missing OCR fields must not prevent an activity page from rendering."""
        row = report_row({})
        self.assertEqual(row["status"], "Unknown")
        self.assertEqual(row["dates"], [])
        self.assertEqual(row["error"], "")

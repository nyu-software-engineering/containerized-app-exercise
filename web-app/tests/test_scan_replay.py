"""Run the local scan report against exports and malformed input."""

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scans.replay import main, read_records

SAMPLE = Path(__file__).parent / "fixtures" / "scans_sample.json"


class ScanReplayTests(unittest.TestCase):
    """Verify the offline entry point's output and error behavior."""

    def invoke(self, *args):
        """Capture both output streams and the status returned to the caller."""
        output = StringIO()
        error = StringIO()
        with redirect_stdout(output), redirect_stderr(error):
            code = main([str(arg) for arg in args])
        return code, output.getvalue(), error.getvalue()

    def test_filter_before_limit(self):
        """A failed scan can be found even when the newest record succeeded."""
        code, output, error = self.invoke(SAMPLE, "--limit", 1, "--status", "failed")
        self.assertEqual(code, 0)
        self.assertEqual(error, "")
        self.assertIn("2026-06-02 13:15 UTC | Failed", output)
        self.assertIn("Error: Unreadable package", output)
        self.assertNotIn("Demo", output)

    def test_limit_keeps_export_order(self):
        """The first line belongs to the first stored example."""
        code, output, _ = self.invoke(SAMPLE, "--limit", 1)
        self.assertEqual(code, 0)
        self.assertIn("Demo", output)
        self.assertIn("2026-06-08 (Best by)", output)
        self.assertNotIn("Unreadable", output)

    def test_empty_filter_result(self):
        """Explain a filter that matches no scans."""
        code, output, _ = self.invoke(SAMPLE, "--status", "unknown")
        self.assertEqual(code, 0)
        self.assertEqual(output.strip(), "No matching scans.")

    def test_newline_export_and_utf8_signature(self):
        """Read database exports with one document per line and blank lines."""
        with TemporaryDirectory() as folder:
            path = Path(folder) / "export.jsonl"
            path.write_text('{"text":"A"}\n\n{"text":"B"}\n', encoding="utf-8-sig")
            self.assertEqual(read_records(path), [{"text": "A"}, {"text": "B"}])

    def test_invalid_record_has_position(self):
        """Report the record or physical line that needs correction."""
        for text, expected in [
            ('[{"text":"A"}, false]', "Record 2"),
            ('{"text":"A"}\n\nwrong', "Line 3"),
        ]:
            with self.subTest(text=text), TemporaryDirectory() as folder:
                path = Path(folder) / "bad.json"
                path.write_text(text, encoding="utf-8")
                code, output, error = self.invoke(path)
                self.assertEqual(code, 1)
                self.assertEqual(output, "")
                self.assertIn(expected, error)

    def test_missing_file(self):
        """A missing export returns a failure without a traceback."""
        with TemporaryDirectory() as folder:
            code, _, error = self.invoke(Path(folder) / "missing.json")
            self.assertEqual(code, 1)
            self.assertIn("Cannot read scan export", error)

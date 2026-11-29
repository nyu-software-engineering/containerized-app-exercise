![Lint-free](https://github.com/nyu-software-engineering/containerized-app-exercise/actions/workflows/lint.yml/badge.svg)

# Containerized App Exercise

Build a containerized app that uses machine learning. See [instructions](./instructions.md) for details.

## Inspect an OCR export

From web-app, use Python 3.13 to preview exported scan records locally:

    python -m scans.replay tests/fixtures/scans_sample.json
    python -m scans.replay tests/fixtures/scans_sample.json --status failed

Input is a JSON array or one document per line, newest first. The report
shows times in UTC, the recognition status and text, and any detected dates
or scanner error. Use --limit to show between one and fifty matching scans.
All sample records are synthetic. These examples run with the Python standard
library, without a database or ML service.

To check export parsing and reporting, run these commands from web-app:

    python -m unittest discover -s tests -p test_scan_replay.py
    python -m unittest discover -s tests -p test_activity_report.py

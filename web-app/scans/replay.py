"""Display a newest-first JSON export of scan records without a web server."""

import argparse
import json
from pathlib import Path
import sys

from scans.activity_report import report_row


def read_records(path):
    """Accept a list of records or one MongoDB export document per line."""
    with path.open(encoding="utf-8-sig") as source:
        content = source.read().strip()
    if not content:
        return []
    if content.startswith("["):
        records = json.loads(content)
        if not isinstance(records, list):
            raise ValueError("Expected a JSON array")
    else:
        records = []
        for line_number, line in enumerate(content.splitlines(), 1):
            if not line.strip():
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError as error:
                raise ValueError(f"Line {line_number}: {error.msg}") from error
    for index, record in enumerate(records, 1):
        if not isinstance(record, dict):
            raise ValueError(f"Record {index} must be a JSON object")
    return records


def render_report(records, status, limit):
    """Write the first matching records in export order."""
    selected = []
    for record in records:
        row = report_row(record)
        if status and row["status"].lower() != status:
            continue
        lines = [f'{row["when"]} | {row["status"]}', f'  {row["text"]}']
        for candidate in row["dates"]:
            lines.append(f'  {candidate["date"]} ({candidate["label"]})')
        if row["error"]:
            lines.append(f'  Error: {row["error"]}')
        selected.append("\n".join(lines))
        if len(selected) == limit:
            break
    return "\n\n".join(selected) if selected else "No matching scans."


def main(argv=None):
    """Inspect recorded OCR responses without contacting the ML service."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    parser.add_argument("--limit", type=int, default=50)
    parser.add_argument("--status", choices=("demo", "failed", "completed", "unknown"))
    args = parser.parse_args(argv)
    if not 1 <= args.limit <= 50:
        parser.error("--limit must be between 1 and 50")
    try:
        records = read_records(args.export)
    except (OSError, ValueError) as error:
        print(f"Cannot read scan export: {error}", file=sys.stderr)
        return 1
    print(render_report(records, args.status, args.limit))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

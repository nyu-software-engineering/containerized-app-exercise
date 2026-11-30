"""Prepare OCR activity for display from a Mongo record or a JSON export."""

from datetime import datetime, timezone


def display_time(value):
    """Accept native datetimes and ISO dates from MongoDB's relaxed JSON."""
    if isinstance(value, dict):
        value = value.get("$date")
    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value)
        except ValueError:
            return value or "Time unavailable"
    if not isinstance(value, datetime):
        return "Time unavailable"
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def display_dates(candidates):
    """Keep the order in which the recognizer found the dates."""
    labels = {
        "best": "Best by",
        "use": "Use by",
        "sell": "Sell by",
        "made": "Production or packaging date",
    }
    result = []
    for candidate in candidates or ():
        if not isinstance(candidate, dict) or not candidate.get("date"):
            continue
        label = candidate.get("label")
        result.append(
            {
                "date": candidate["date"],
                "label": labels.get(label, label or "Unspecified"),
            }
        )
    return result


def report_row(record):
    """Present scan text, dates and failures without modifying a stored scan."""
    if record.get("status") == "failed":
        status = "Failed"
    elif record.get("engine") == "demo":
        status = "Demo"
    elif record.get("status") == "done":
        status = "Completed"
    else:
        status = "Unknown"
    return {
        "when": display_time(record.get("time")),
        "status": status,
        "text": record.get("text") or "No recognized text",
        "dates": display_dates(record.get("dates")),
        "error": record.get("error") or "",
    }

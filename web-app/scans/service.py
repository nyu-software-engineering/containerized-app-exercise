"""Read scan activity from shared storage."""

MAX_REQUEST_BYTES = 10_000_000


def recent_scans(db):
    """Return the most recent scan activity, including failed recognition."""
    return list(db.scans.find().sort([("time", -1), ("_id", -1)]).limit(50))

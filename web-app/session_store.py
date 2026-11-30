from datetime import datetime, timezone
from bson import ObjectId
from bson.errors import InvalidId


def create_pending_session(db, fs, file, mime_type, label=None):
    """Store audio file in GridFS and create a pending session in the database."""

    audio_id = fs.put(file.stream, content_type=mime_type)

    result = db.sessions.insert_one(
        {
            "created_at": datetime.now(timezone.utc),
            "label": label or None,
            "status": "pending",
            "audio_id": audio_id,
            "mime_type": mime_type,
        }
    )
    return str(result.inserted_id)


SUMMARY_FIELDS = {
    "_id": 1,
    "label": 1,
    "created_at": 1,
    "status": 1,
    "filler_per_min": 1,
    "wpm": 1,
}


def list_sessions(db):
    """List all sessions with summary information, sorted by creation date descending"""
    cursor = db.sessions.find({}, SUMMARY_FIELDS).sort("created_at", -1)
    return [
        {
            "id": str(session["_id"]),
            "label": session.get("label"),
            "created_at": _to_iso(session["created_at"]),
            "status": session["status"],
            "filler_per_min": session.get("filler_per_min"),
            "wpm": session.get("wpm"),
        }
        for session in cursor
    ]


def get_session(db, session_id):
    """Retrieve a session by its ID, returning None if not found or invalid ID"""
    try:
        obj_id = ObjectId(session_id)
    except (InvalidId, TypeError):
        return None
    doc = db.sessions.find_one({"_id": obj_id})
    if doc is None:
        return None
    return _cp_session(doc)


def _cp_session(doc):
    out = dict(doc)
    out["_id"] = str(out["_id"])
    out.pop("audio_id", None)
    for key in ("created_at", "processed_at"):
        out[key] = _to_iso(out.get(key))
    return out


def _to_iso(date):
    if isinstance(date, datetime):
        return date.replace(tzinfo=timezone.utc).isoformat()
    return date


TREND_AGGREGATION_PIPELINE = [
    {"$match": {"status": "done"}},
    {"$sort": {"created_at": 1}},
    {"$project": {"_id": 0, "created_at": 1, "filler_per_min": 1, "wpm": 1}},
]

TOP_FILLER_AGGREGATION_PIPELINE = [
    {"$match": {"status": "done"}},
    {"$project": {"pairs": {"$objectToArray": "$filler_counts"}}},
    {"$unwind": "$pairs"},
    {"$group": {"_id": "$pairs.k", "count": {"$sum": "$pairs.v"}}},
    {"$sort": {"count": -1, "_id": 1}},
    {"$limit": 5},
    {"$project": {"_id": 0, "word": "$_id", "count": 1}},
]


def get_stats(db):
    """Get statistics across all sessions about filler words and trends over time"""
    trend = [
        {**row, "created_at": _to_iso(row["created_at"])}
        for row in db.sessions.aggregate(TREND_AGGREGATION_PIPELINE)
    ]
    return {
        "trend": trend,
        "top_fillers": list(db.sessions.aggregate(TOP_FILLER_AGGREGATION_PIPELINE)),
    }

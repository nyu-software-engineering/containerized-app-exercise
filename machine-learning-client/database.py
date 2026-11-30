"""Database helpers for the machine learning client"""

import os
from functools import lru_cache

from bson import ObjectId
from bson.errors import InvalidId
from pymongo import MongoClient

COLLECTION = "recordings"


@lru_cache(
    maxsize=1
)  # Prevents the application from creating new clients when requesting the same URI
def get_client(uri):
    """Create the MongoDB client once and reuse it"""
    return MongoClient(uri)


def get_db():
    """Return the database named in MONGO_URI (defaults to local Mongo)"""
    uri = os.environ.get("MONGO_URI", "mongodb://localhost:27017/voiceproject")
    return get_client(uri).get_default_database("voiceproject")


def get_pending(limit=1):
    """Return pending recordings, oldest first"""
    cursor = (
        get_db()[COLLECTION]
        .find({"status": "pending"})
        .sort("created_at", 1)
        .limit(limit)
    )
    return list(cursor)


def save_result(recording_id, transcript, stats, score=None):
    """Save analysis results and mark the recording as done"""
    try:
        object_id = ObjectId(recording_id)
    except (InvalidId, TypeError):
        return False

    update = {
        "status": "done",
        "transcript": transcript,
        "stats": stats,
    }

    if score is not None:
        update["score"] = score

    result = get_db()[COLLECTION].update_one(
        {"_id": object_id},
        {"$set": update},
    )

    return result.matched_count == 1


def mark_error(recording_id, message=""):
    """Mark a recording as failed and store the error message"""
    try:
        object_id = ObjectId(recording_id)
    except (InvalidId, TypeError):
        return False

    result = get_db()[COLLECTION].update_one(
        {"_id": object_id},
        {
            "$set": {
                "status": "error",
                "error": message,
            }
        },
    )

    return result.matched_count == 1

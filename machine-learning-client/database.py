"""MongoDB storage for gesture recognition results."""

import logging
import os
from datetime import datetime, timezone

from pymongo import MongoClient
from pymongo.errors import PyMongoError

logger = logging.getLogger(__name__)

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
MONGO_DBNAME = os.getenv("MONGO_DBNAME", "simon_says")

_state = {"client": None}


def get_collection():
    """Return the recognitions collection, connecting on first use."""
    if _state["client"] is None:
        _state["client"] = MongoClient(MONGO_URI, serverSelectionTimeoutMS=2000)
    return _state["client"].get_database(MONGO_DBNAME).recognitions


def set_client(client):
    """Replace the shared MongoDB client, mainly for tests."""
    _state["client"] = client


def build_record(gesture, image, size_bytes, processing_ms):
    """Describe one analyzed image and its recognized gesture."""
    return {
        "gesture": gesture,
        "hand_detected": gesture != "no_hand",
        "width": int(image.shape[1]),
        "height": int(image.shape[0]),
        "size_bytes": int(size_bytes),
        "processing_ms": round(float(processing_ms), 1),
        "created_at": datetime.now(timezone.utc),
    }


def save_recognition(record):
    """Store a recognition record and return True on success."""
    try:
        get_collection().insert_one(record)
    except PyMongoError as error:
        logger.warning("Could not store recognition: %s", error)
        return False
    return True

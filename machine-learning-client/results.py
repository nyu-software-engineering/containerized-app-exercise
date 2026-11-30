"""Saves what the ML client finds in each frame to MongoDB."""

from datetime import datetime, timezone

from pymongo.errors import PyMongoError

COLLECTION = "frame_results"


def build_record(game_id, result, blink_count, now=None):
    """Turn one frame's analysis into a database record."""

    return {
        "game_id": game_id,
        "face_found": bool(result.get("face_found", False)),
        "eyes_open": bool(result.get("eyes_open", True)),
        "ear": result.get("ear"),
        "blink_count": blink_count,
        "created_at": now or datetime.now(timezone.utc),
    }


def save_result(database, record):
    """Save one record and return True if it worked.

    A database problem should not stop the game, so errors are
    reported by returning False instead of raising.
    """

    if database is None:
        return False

    try:
        database[COLLECTION].insert_one(record)
    except PyMongoError:
        return False

    return True


def results_for_game(database, game_id):
    """Return every saved record for a game, oldest first."""

    cursor = database[COLLECTION].find({"game_id": game_id}, {"_id": 0})

    return list(cursor.sort("created_at", 1))

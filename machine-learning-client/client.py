"""Process pending recording sessions from MongoDB."""

import os
import time
from datetime import datetime, timezone

from gridfs import GridFS
from pymongo import MongoClient

from metrics import calculate_metrics
from transcribe import Transcriber


def process_one(database, transcriber):
    """Claim and process one session. Return False when the queue is empty."""
    sessions = database["sessions"]
    session = sessions.find_one_and_update(
        {"status": "pending"}, {"$set": {"status": "processing"}}
    )
    if session is None:
        return False

    try:
        with GridFS(database).get(session["audio_id"]) as audio:
            recording = transcriber.transcribe(audio)
        result = calculate_metrics(recording["words"], recording["duration_sec"])
        result.update(
            transcript=recording["transcript"],
            duration_sec=recording["duration_sec"],
            status="done",
            error=None,
        )
    except Exception as error:  # pylint: disable=broad-exception-caught
        result = {"status": "error", "error": str(error) or type(error).__name__}

    result["processed_at"] = datetime.now(timezone.utc)
    sessions.update_one(
        {"_id": session["_id"], "status": "processing"}, {"$set": result}
    )
    return True


def main():
    """Load the model once and poll for recordings."""
    uri = os.environ.get("MONGO_URI", "mongodb://localhost:27017/")
    name = os.environ.get("MONGO_DB_NAME", "filler_word_coach")
    with MongoClient(uri) as mongo:
        database = mongo[name]
        transcriber = Transcriber()
        while True:
            if not process_one(database, transcriber):
                time.sleep(1)


if __name__ == "__main__":
    main()

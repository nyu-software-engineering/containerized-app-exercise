"""Tests for the ML database helpers"""

from datetime import datetime, timedelta, timezone
from bson import ObjectId

import database


def add_recording(test_db, status="pending", age_minutes=0):
    """Insert a recording and return its ObjectId"""
    created = datetime.now(timezone.utc) - timedelta(minutes=age_minutes)

    doc = {
        "created_at": created,
        "status": status,
        "audio_path": "/data/audio/test.webm",
    }

    return test_db[database.COLLECTION].insert_one(doc).inserted_id


def test_get_pending_only_pending_oldest_first(test_db):
    """Only pending recordings are returned, oldest first"""
    newer = add_recording(test_db, age_minutes=1)
    older = add_recording(test_db, age_minutes=10)

    add_recording(test_db, status="done")

    pending = database.get_pending(limit=5)

    assert [doc["_id"] for doc in pending] == [
        older,
        newer,
    ]

    assert all(doc["status"] == "pending" for doc in pending)


def test_get_pending_empty():
    """No pending recordings returns an empty list"""
    assert database.get_pending() == []


def test_save_result_marks_done(test_db):
    """Analysis results are stored and status becomes done"""
    recording_id = add_recording(test_db)

    stats = {
        "duration_sec": 3.2,
        "avg_loudness_db": -25.0,
        "max_loudness_db": -12.0,
        "min_loudness_db": -40.0,
    }

    assert (
        database.save_result(
            recording_id,
            stats,
        )
        is True
    )

    doc = test_db[database.COLLECTION].find_one({"_id": recording_id})

    assert doc["status"] == "done"
    assert doc["stats"] == stats
    assert "score" not in doc


def test_save_result_with_score(test_db):
    """An optional score is stored when supplied"""
    recording_id = add_recording(test_db)

    database.save_result(
        recording_id,
        {},
        score=0.8,
    )

    doc = test_db[database.COLLECTION].find_one({"_id": recording_id})

    assert doc["score"] == 0.8


def test_save_result_with_sounds(test_db):
    """Sound classifications are stored when supplied"""
    recording_id = add_recording(test_db)

    sounds = [
        {"label": "Speech", "score": 0.93},
        {"label": "Music", "score": 0.37},
    ]

    assert (
        database.save_result(
            recording_id,
            stats={"duration_sec": 3.2},
            sounds=sounds,
        )
        is True
    )

    doc = test_db[database.COLLECTION].find_one({"_id": recording_id})

    assert doc["status"] == "done"
    assert doc["sounds"] == sounds
    assert "transcript" not in doc


def test_save_result_unknown_id():
    """Updating a nonexistent recording returns False"""
    assert (
        database.save_result(
            ObjectId(),
            {},
        )
        is False
    )


def test_save_result_invalid_id():
    """Malformed recording IDs return False"""
    assert (
        database.save_result(
            "not-an-id",
            {},
        )
        is False
    )


def test_mark_error(test_db):
    """Errors update the status and store the message"""
    recording_id = add_recording(test_db)

    assert (
        database.mark_error(
            recording_id,
            "bad audio",
        )
        is True
    )

    doc = test_db[database.COLLECTION].find_one({"_id": recording_id})

    assert doc["status"] == "error"
    assert doc["error"] == "bad audio"


def test_mark_error_invalid_id():
    """Malformed IDs return False"""
    assert database.mark_error("not-an-id") is False


def test_mark_error_unknown_id():
    """Nonexistent recordings return False"""
    assert database.mark_error(ObjectId()) is False


def test_get_db_uses_mongo_uri(test_db):
    """The configured MongoDB database is selected"""
    assert test_db.name == "voiceproject_ml_test"

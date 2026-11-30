import io
from datetime import datetime

import gridfs
import mongomock
import pytest
from bson import ObjectId
from werkzeug.datastructures import FileStorage

import session_store


@pytest.fixture
def db():
    return mongomock.MongoClient().db


def done_session(created_at, filler_counts=None):
    return {
        "created_at": created_at,
        "status": "done",
        "filler_counts": filler_counts or {},
        "filler_per_min": 5.0,
        "wpm": 100.0,
    }


def test_get_missing_id_returns_none(db):
    assert session_store.get_session(db, str(ObjectId())) is None


# createPendingSession()


# getStats()
def test_get_stats_empty(db):
    stats = session_store.get_stats(db)
    assert stats["trend"] == []
    assert stats["top_fillers"] == []


def test_stats_chronological_order(db):
    db.sessions.insert_many(
        [
            done_session(datetime(2026, 11, 22)),
            done_session(datetime(2025, 11, 22)),
            done_session(datetime(2027, 11, 22)),
        ]
    )
    stats = session_store.get_stats(db)
    assert [row["created_at"] for row in stats["trend"]] == [
        "2025-11-22T00:00:00+00:00",
        "2026-11-22T00:00:00+00:00",
        "2027-11-22T00:00:00+00:00",
    ]


def test_stats_limit_five(db):
    db.sessions.insert_one(
        done_session(
            datetime(2026, 11, 22),
            {
                "um": 7,
                "uh": 6,
                "like": 5,
                "so": 4,
                "actually": 3,
                "basically": 2,
                "er": 1,
            },
        )
    )
    words = [row["word"] for row in session_store.get_stats(db)["top_fillers"]]
    assert words == ["um", "uh", "like", "so", "actually"]


def test_stats_top_fillers(db):
    db.sessions.insert_many(
        [
            done_session(datetime(2026, 11, 20), {"um": 2}),
            done_session(datetime(2026, 11, 21), {"um": 3, "uh": 1}),
            {
                "created_at": datetime(2026, 11, 22),
                "status": "pending",
                "filler_counts": {"um": 99},
            },
        ]
    )
    stats = session_store.get_stats(db)
    assert session_store.get_stats(db)["top_fillers"] == [
        {"word": "um", "count": 5},
        {"word": "uh", "count": 1},
    ]


def test_stats_no_fillers(db):
    """Done sessions with no fillers: nothing to rank, but still on the trend."""
    db.sessions.insert_many(
        [
            done_session(datetime(2026, 11, 22), {}),
            done_session(datetime(2025, 11, 22), {}),
        ]
    )
    stats = session_store.get_stats(db)
    assert stats["top_fillers"] == []
    assert len(stats["trend"]) == 2


def test_stats_only_done(db):
    db.sessions.insert_many(
        [
            done_session(datetime(2026, 11, 22), {"um": 1}),
            {
                "created_at": datetime(2025, 11, 22),
                "status": "pending",
                "filler_counts": {"um": 2},
            },
            {
                "created_at": datetime(2027, 11, 22),
                "status": "error",
                "filler_counts": {"um": 3},
            },
        ]
    )
    stats = session_store.get_stats(db)
    assert stats["top_fillers"] == [
        {"word": "um", "count": 1},
    ]

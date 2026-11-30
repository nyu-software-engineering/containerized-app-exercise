"""Tests for saving frame results to MongoDB."""

from datetime import datetime, timezone
from types import SimpleNamespace

import mongomock
from pymongo.errors import PyMongoError

from app import create_app
from results import COLLECTION, build_record, results_for_game, save_result

FIXED_TIME = datetime(2026, 11, 29, 12, 0, tzinfo=timezone.utc)


def broken_insert(record):
    """Act like the database is down."""
    raise PyMongoError(f"could not save {record['game_id']}")


def broken_database():
    """A database whose inserts always fail."""
    collection = SimpleNamespace(insert_one=broken_insert)
    return {COLLECTION: collection}


def fake_database():
    """A fresh in-memory database."""
    return mongomock.MongoClient().blink_test


def test_build_record_keeps_the_analysis():
    """A record holds the game, the eye state and the blink count."""

    result = {"face_found": True, "eyes_open": False, "ear": 0.15}
    record = build_record("g1", result, 3, now=FIXED_TIME)

    assert record == {
        "game_id": "g1",
        "face_found": True,
        "eyes_open": False,
        "ear": 0.15,
        "blink_count": 3,
        "created_at": FIXED_TIME,
    }


def test_build_record_fills_in_missing_fields():
    """Missing fields get safe defaults and a current timestamp."""

    record = build_record("g1", {}, 0)

    assert record["face_found"] is False
    assert record["eyes_open"] is True
    assert record["ear"] is None
    assert record["created_at"].tzinfo is timezone.utc


def test_save_result_stores_the_record():
    """A saved record can be read back from the database."""

    database = fake_database()
    record = build_record("g1", {"face_found": True, "eyes_open": True}, 0)

    assert save_result(database, record) is True
    assert database[COLLECTION].count_documents({}) == 1
    assert database[COLLECTION].find_one({}, {"_id": 0})["game_id"] == "g1"


def test_save_result_without_a_database():
    """With no database, nothing is saved and nothing breaks."""

    record = build_record("g1", {}, 0)

    assert save_result(None, record) is False
    assert save_result(broken_database(), record) is False
    assert record["game_id"] == "g1"


def test_results_for_game_returns_only_that_game_in_order():
    """Records come back for one game, oldest first."""

    database = fake_database()
    later = datetime(2026, 11, 29, 12, 5, tzinfo=timezone.utc)

    save_result(database, build_record("g1", {}, 2, now=later))
    save_result(database, build_record("g1", {}, 1, now=FIXED_TIME))
    save_result(database, build_record("g2", {}, 9, now=FIXED_TIME))

    records = results_for_game(database, "g1")

    assert [record["blink_count"] for record in records] == [1, 2]
    assert all(record["game_id"] == "g1" for record in records)
    assert not results_for_game(database, "missing")


def test_endpoint_saves_every_frame(readings, frame):
    """Each frame sent to the service is saved with its blink count."""

    database = fake_database()

    def analyzer(_image):
        return readings.pop(0)

    readings.append({"face_found": True, "eyes_open": True, "ear": 0.3})
    readings.append({"face_found": True, "eyes_open": False, "ear": 0.1})
    readings.append({"face_found": False, "eyes_open": True, "ear": None})

    client = create_app(analyzer=analyzer, database=database).test_client()
    responses = [
        client.post("/process_frame", json={"game_id": "g1", "image": frame()})
        for _ in range(3)
    ]
    records = results_for_game(database, "g1")

    assert all(response.get_json()["saved"] is True for response in responses)
    assert [record["blink_count"] for record in records] == [0, 1, 1]
    assert [record["ear"] for record in records] == [0.3, 0.1, None]
    assert records[2]["face_found"] is False


def test_endpoint_still_works_when_saving_fails(frame):
    """A database problem does not stop the blink count."""

    client = create_app(
        analyzer=lambda _image: {"face_found": True, "eyes_open": False},
        database=broken_database(),
    ).test_client()

    response = client.post("/process_frame", json={"game_id": "g1", "image": frame()})

    assert response.status_code == 200
    assert response.get_json()["blink_count"] == 1
    assert response.get_json()["saved"] is False

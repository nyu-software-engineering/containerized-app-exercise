"""Unit tests for the web application's MongoDB storage."""

from datetime import datetime
from unittest.mock import patch

from pymongo.errors import PyMongoError

import database


def test_get_db_connects_on_first_use():
    """Check that a client is created when none exists."""
    database.set_client(None)

    assert database.get_db().name == database.MONGO_DBNAME


def test_clean_player():
    """Check that player names are trimmed and defaulted."""
    assert database.clean_player("  Sam  ") == "Sam"
    assert database.clean_player("") == "Anonymous"
    assert database.clean_player(None) == "Anonymous"
    assert len(database.clean_player("x" * 50)) == 30


def test_create_game(mongo):
    """Check that a new game is stored."""
    assert database.create_game("g1", 5, "Sam") is True

    game = mongo.games.find_one({"game_id": "g1"})
    assert game["player"] == "Sam"
    assert game["max_rounds"] == 5
    assert game["finished"] is False


def test_record_attempt(mongo):
    """Check that an instruction result is stored."""
    attempt = {
        "gesture": "fist",
        "simon_says": True,
        "detected_gesture": "fist",
        "correct": True,
        "score": 1,
    }

    assert database.record_attempt("g1", 1, attempt) is True

    stored = mongo.attempts.find_one({"game_id": "g1"})
    assert stored["detected_gesture"] == "fist"
    assert stored["correct"] is True


def test_record_round_updates_game(mongo):
    """Check that finished rounds update the game's totals."""
    database.create_game("g1", 2)
    database.record_round("g1", 3)
    database.record_round("g1", 1, finished=True)

    game = mongo.games.find_one({"game_id": "g1"})
    assert game["rounds_played"] == 2
    assert game["best_score"] == 3
    assert game["finished"] is True


def test_high_score_and_history():
    """Check the high score and that history is newest first."""
    assert database.get_high_score() == 0

    times = [datetime(2026, 1, 1), datetime(2026, 1, 2)]
    with patch("database.now", side_effect=times):
        database.create_game("g1", 5)
        database.create_game("g2", 5)
    database.record_round("g1", 4)

    history = database.get_game_history()

    assert database.get_high_score() == 4
    assert [game["game_id"] for game in history] == ["g2", "g1"]
    assert "_id" not in history[0]


def test_database_unavailable():
    """Check that every function survives MongoDB being down."""
    with patch("database.get_db", side_effect=PyMongoError("down")):
        assert database.create_game("g1", 5) is False
        assert database.record_attempt("g1", 1, {}) is False
        assert database.record_round("g1", 1) is False
        assert database.get_high_score() == 0
        assert not database.get_game_history()

"""Exercise one worker iteration with in-memory MongoDB and GridFS."""

from unittest.mock import Mock

import mongomock
import pytest
from gridfs import GridFS
from mongomock.gridfs import enable_gridfs_integration

import client
from client import process_one


@pytest.fixture
def database():
    enable_gridfs_integration()
    return mongomock.MongoClient().filler_word_coach


def test_process_pending_session(database):
    audio_id = GridFS(database).put(b"test recording")
    session_id = database.sessions.insert_one(
        {"status": "pending", "audio_id": audio_id}
    ).inserted_id

    def transcribe(audio):
        assert database.sessions.find_one({"_id": session_id})["status"] == "processing"
        assert audio.read() == b"test recording"
        return {
            "transcript": "Um",
            "duration_sec": 2,
            "words": [{"word": "Um", "start": 0, "end": 1}],
        }

    worker = Mock()
    worker.transcribe.side_effect = transcribe
    assert process_one(database, worker)
    session = database.sessions.find_one({"_id": session_id})
    assert session["status"] == "done"
    assert session["error"] is None and session["processed_at"]
    assert session["transcript"] == "Um" and session["duration_sec"] == 2
    assert session["filler_counts"] == {"um": 1}
    assert session["wpm"] == 30
    assert not process_one(database, worker)
    worker.transcribe.assert_called_once()


def test_failed_transcription(database):
    audio_id = GridFS(database).put(b"invalid")
    session_id = database.sessions.insert_one(
        {"audio_id": audio_id, "status": "pending"}
    ).inserted_id
    worker = Mock()
    worker.transcribe.side_effect = ValueError("invalid audio")
    assert process_one(database, worker)
    session = database.sessions.find_one({"_id": session_id})
    assert session["status"] == "error"
    assert session["error"] == "invalid audio"
    assert session["processed_at"]
    assert not process_one(database, worker)


def test_idle_worker_polls_configured_database(monkeypatch):
    connect = Mock()
    worker = Mock()
    process = Mock(side_effect=[True, False])
    sleep = Mock(side_effect=KeyboardInterrupt)
    monkeypatch.setenv("MONGO_URI", "mongodb://example.test/")
    monkeypatch.setenv("MONGO_DB_NAME", "practice")
    monkeypatch.setattr(client, "MongoClient", connect)
    monkeypatch.setattr(client, "Transcriber", worker)
    monkeypatch.setattr(client, "process_one", process)
    monkeypatch.setattr(client.time, "sleep", sleep)

    mongo = mongomock.MongoClient()
    connect.return_value = mongo
    with pytest.raises(KeyboardInterrupt):
        client.main()

    connect.assert_called_once_with("mongodb://example.test/")
    worker.assert_called_once_with()
    assert process.call_count == 2
    for args, _ in process.call_args_list:
        assert args == (mongo.practice, worker.return_value)
    sleep.assert_called_once_with(1)

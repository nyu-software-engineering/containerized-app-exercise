"""Tests for the MongoDB connection."""

import mongomock
import mongomock.gridfs

import numpy as np
import main



def test_connect_to_database(monkeypatch):
    """Test that the client connects to the TACTILE database."""
    monkeypatch.setattr("main.pymongo.MongoClient", mongomock.MongoClient)

    client, database = main.connect_to_database()

    assert database.name == "tactile"
    assert client is not None

    client.close()


def test_main_without_audio_file(monkeypatch, capsys):
    """Test retrieving a sound that has no associated audio file."""

    mongomock.gridfs.enable_gridfs_integration()

    client = mongomock.MongoClient()
    database = client["tactile"]
    database.sounds.insert_one({"name": "Paper Crinkle"})

    monkeypatch.setattr(
        main,
        "connect_to_database",
        lambda: (client, database),
    )

    main.main()

    output = capsys.readouterr().out

    assert "Found sound: Paper Crinkle" in output
    assert "No audio file associated with this sound." in output
    assert "Connected to MongoDB database: tactile" in output


def test_get_audio_analysis():
    """Test retrieving saved audio analysis."""
    client = mongomock.MongoClient()
    database = client["tactile"]

    analysis = {
        "tempo": 120.0,
        "rms_energy": 0.05,
    }

    result = database.sounds.insert_one({"name": "Paper Crinkle", "analysis": analysis})

    retrieved = main.get_audio_analysis(database, result.inserted_id)

    assert retrieved == analysis
    client.close()


def test_get_audio_analysis_missing():
    """Test for retrieving analysis for a nonexistent sound."""
    client = mongomock.MongoClient()
    database = client["tactile"]

    result = main.get_audio_analysis(database, "000000000000000000000000")

    assert result is None
    client.close()


def test_save_transformed_audio():
    """Test saving transformed audio to GridFS."""
    mongomock.gridfs.enable_gridfs_integration()

    client = mongomock.MongoClient()
    database = client["tactile"]

    sound = database.sounds.insert_one({"name": "Metal Tapping"})

    audio = np.random.randn(22050) * 0.1

    main.save_transformed_audio(database, sound.inserted_id, audio, 22050)

    updated_sound = database.sounds.find_one({"_id": sound.inserted_id})

    assert "transformed_audio_file_id" in updated_sound

    client.close()


def test_main_processes_audio_file(monkeypatch):
    """Test that main processes an upload recording and saves its analysis."""
    client = mongomock.MongoClient()
    database = client["tactile"]

    database.sounds.insert_one(
        {
            "name": "paper-crinkle-test",
            "audio_file_id": "fake-audio-id",
            "instrument": "percussion",
            "genre": "ambient",
        }
    )

    class FakeAudioFile:
        """Mock an audio file retrieved from GridFS."""
        filename = "test-audio.webm"
        metadata = {}
        length = 1024

        def read(self):
            """Return mock audio file contents."""
            return b"fake-audio-data"

    class FakeGridFS:
        """Mock GridFS for testing audio retrieval."""
        def __init__(self, database):
            """Initialize the mock GridFS instance."""
            self.database = database

        def get(self, _file_id):
            """Return a mock audio file for the requested ID."""
            return FakeAudioFile()

    audio = np.random.randn(22050) * 0.1
    analysis = {
        "tempo": 120.0,
        "spectral_centroid": 1000.0,
        "spectral_bandwidth": 500.0,
        "zero_crossing_rate": 0.1,
        "rms_energy": 0.05,
    }

    monkeypatch.setattr(main, "connect_to_database", lambda: (client, database))
    monkeypatch.setattr(main.gridfs, "GridFS", FakeGridFS)
    monkeypatch.setattr(main.librosa, "load", lambda *args, **kwargs: (audio, 22050))
    monkeypatch.setattr(main, "analyze_audio", lambda *args: analysis)
    monkeypatch.setattr(main, "transform_audio", lambda *args: audio)
    monkeypatch.setattr(main, "apply_genre", lambda *args: audio)
    monkeypatch.setattr(main, "save_transformed_audio", lambda *args: None)

    main.main()

    updated_sound = database.sounds.find_one({"name": "paper-crinkle-test"})

    assert updated_sound["analysis"] == analysis

    client.close()

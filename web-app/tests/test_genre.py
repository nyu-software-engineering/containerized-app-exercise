"""Tests for updating a sound's genre."""

from bson import ObjectId
from app import db


def test_update_genre(client, user_id):
    """Updating a genre queues the sound for reprocessing."""
    sound_id = db.sounds.insert_one(
        {
            "user_id": user_id,
            "name": "Glass tap",
            "instrument": "percussion",
            "genre": "ambient",
            "processing_status": "completed",
            "transformed_audio_file_id": ObjectId(),
        }
    ).inserted_id

    response = client.post(
        f"/sounds/{sound_id}/genre",
        data={"genre": "electronic"},
    )

    assert response.status_code == 302

    sound = db.sounds.find_one({"_id": sound_id})
    assert sound["genre"] == "electronic"
    assert sound["processing_status"] == "pending"
    assert "transformed_audio_file_id" not in sound


def test_invalid_genre(client, user_id):
    """An unsupported genre is rejected."""
    sound_id = db.sounds.insert_one(
        {
            "user_id": user_id,
            "genre": "ambient",
        }
    ).inserted_id

    response = client.post(
        f"/sounds/{sound_id}/genre",
        data={"genre": "invalid"},
    )

    assert response.status_code == 400
    assert db.sounds.find_one({"_id": sound_id})["genre"] == "ambient"


def test_genre_bad_id(client):
    """An invalid sound ID returns 404."""
    response = client.post(
        "/sounds/invalid/genre",
        data={"genre": "lofi"},
    )

    assert response.status_code == 404


def test_genre_missing_sound(client):
    """A nonexistent sound returns 404."""
    response = client.post(
        f"/sounds/{ObjectId()}/genre",
        data={"genre": "lofi"},
    )

    assert response.status_code == 404


def test_genre_someone_elses_sound(client):
    """Users cannot change another user's sound genre."""
    sound_id = db.sounds.insert_one(
        {
            "user_id": str(ObjectId()),
            "genre": "ambient",
        }
    ).inserted_id

    response = client.post(
        f"/sounds/{sound_id}/genre",
        data={"genre": "electronic"},
    )

    assert response.status_code == 404
    assert db.sounds.find_one({"_id": sound_id})["genre"] == "ambient"

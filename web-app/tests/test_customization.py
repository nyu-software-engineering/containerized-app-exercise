"""Tests for instrument customization."""

import pytest
from bson.objectid import ObjectId
from app import db


@pytest.fixture(name="sound_id")
def create_sound(user_id):
    """Create a sound for customization tests."""
    return db.sounds.insert_one(
        {
            "user_id": user_id,
            "name": "Glass tap",
            "material": "glass",
            "instrument": {"type": "bell"},
            "volume": 75,
            "playback_speed": 1.2,
            "pitch": 2,
            "analysis": {"note": "A5"},
            "audio_id": ObjectId(),
        }
    ).inserted_id


@pytest.mark.parametrize(
    "settings,status",
    [
        ((50, 1.5, 3), 302),
        ((100, 1, 0), 302),
        ((150, 1, 0), 400),
        ((50, 3, 0), 400),
        ((50, 1, 15), 400),
    ],
)
def test_customization(client, sound_id, settings, status):
    """Test saving, resetting, and validating audio settings."""
    volume, speed, pitch = settings
    original = db.sounds.find_one({"_id": sound_id})

    response = client.post(
        f"/sounds/{sound_id}/edit",
        data={
            "name": "Glass tap",
            "material": "glass",
            "instrument": "bell",
            "volume": volume,
            "playback_speed": speed,
            "pitch": pitch,
        },
    )

    assert response.status_code == status
    sound = db.sounds.find_one({"_id": sound_id})

    if status == 302:
        assert sound["volume"] == volume
        assert sound["playback_speed"] == speed
        assert sound["pitch"] == pitch
        assert sound["analysis"] == original["analysis"]
        assert sound["audio_id"] == original["audio_id"]
    else:
        assert sound == original

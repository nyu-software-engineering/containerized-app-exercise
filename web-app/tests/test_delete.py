"""tests for deleting sound"""

from bson import ObjectId
from app import app, db

def test_delete_needs_login(user_id):
    """tests if deleting requires log in"""
    sound = db.sounds.insert_one({"user_id": user_id, "name": "sound"})
    response = app.test_client().post(f"/sounds/{sound.inserted_id}/delete")
    assert response.status_code == 302
    assert db.sounds.find_one({"_id": sound.inserted_id}) is not None

def test_delete(client, user_id):
    """tests if delete properly deletes sounds from db"""

    sound = db.sounds.insert_one(
        {
            "user_id": user_id,
            "name": "name",
            "audio_file_id": None,
        }
    )

    response = client.post(
        f"/sounds/{sound.inserted_id}/delete",
        follow_redirects=False,
    )

    assert response.status_code == 302
    assert db.sounds.find_one({"_id": sound.inserted_id}) is None
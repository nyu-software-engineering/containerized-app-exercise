from http import client
import io
from datetime import datetime
from bson import ObjectId

import session_store

WEBM = b"\x1a\x45\xdf\xa3" + b"\x00" * 20


def upload_helper(
    client, data=WEBM, filename="test.webm", content_type="audio/webm", label=None
):
    """Helper function to upload a file to the /upload endpoint."""
    form = {"audio": (io.BytesIO(data), filename, content_type)}
    if label is not None:
        form["label"] = label
    return client.post("/api/sessions", data=form, content_type="multipart/form-data")


# POST /api/sessions
def test_upload_returns_201_and_id(client):
    upload_response = upload_helper(client)
    assert upload_response.status_code == 201
    json_data = upload_response.get_json()
    assert "id" in json_data


def test_upload_creates_pending_session(client, app):
    upload_response = upload_helper(client)
    session_id = upload_response.get_json()["id"]
    session_doc = app.db.sessions.find_one({"_id": ObjectId(session_id)})
    assert session_doc is not None
    assert session_doc["status"] == "pending"


def test_upload_invalid_file_returns_400(client):
    response = upload_helper(
        client, data=b"invalid", filename="test.txt", content_type="text/plain"
    )
    assert response.status_code == 400
    json_data = response.get_json()
    assert "error" in json_data
    assert "Invalid file type" in json_data["error"]


def test_upload_empty_file_returns_400(client):
    response = upload_helper(
        client, data=b"", filename="empty.webm", content_type="audio/webm"
    )
    assert response.status_code == 400
    json_data = response.get_json()
    assert "error" in json_data
    assert json_data["error"] == "Audio file is empty"


def test_upload_too_large_file_returns_413(client, app):
    app.config["MAX_CONTENT_LENGTH"] = 10
    response = upload_helper(client)
    assert response.status_code == 413


# GET /api/sessions


def test_list_empty(client):
    response = client.get("/api/sessions")
    assert response.status_code == 200
    json_data = response.get_json()
    assert isinstance(json_data, list)
    assert len(json_data) == 0


def test_list_after_upload(client):
    upload_helper(client)
    response = client.get("/api/sessions")
    assert response.status_code == 200
    json_data = response.get_json()
    assert isinstance(json_data, list)
    assert len(json_data) == 1
    session = json_data[0]
    assert "id" in session
    assert "status" in session


# GET /api/sessions/<session_id>
def test_sucessful_retrival(client):
    upload_response = upload_helper(client)
    session_id = upload_response.get_json()["id"]
    response = client.get(f"/api/sessions/{session_id}")
    assert response.status_code == 200
    json_data = response.get_json()
    assert json_data["_id"] == session_id
    assert "audio_id" not in json_data


def test_invalid_session_id_returns_404(client):
    response = client.get("/api/sessions/invalid-id")
    assert response.status_code == 404
    json_data = response.get_json()
    assert "error" in json_data
    assert json_data["error"] == "Session not found"


def test_unknown_session_id_returns_404(client):
    response = client.get(f"/api/sessions/{ObjectId()}")
    assert response.status_code == 404


# GET /api/stats
def test_stats_empty(client):
    response = client.get("/api/stats")
    assert response.status_code == 200
    json_data = response.get_json()
    assert "trend" in json_data
    assert isinstance(json_data["trend"], list)
    assert len(json_data["trend"]) == 0

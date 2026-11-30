"""Test photo handling, scan review, and the ML service contract."""

from datetime import datetime, timezone
from io import BytesIO
from unittest.mock import Mock

import pytest
import requests
from bson import ObjectId
from PIL import Image
from pymongo.errors import ServerSelectionTimeoutError

from inventory import repository
from scans import service
from tests.helpers import FOOD, hidden

DATE = {"date": "2026-12-03", "label": "best", "raw": "12/03/26"}


def image_file(image_format="PNG"):
    """Return a small, valid image stream for upload."""
    stream = BytesIO()
    Image.new("RGB", (12, 8), "white").save(stream, format=image_format)
    return BytesIO(stream.getvalue())


def upload(client, image=None):
    """Submit a package photo using the browser form."""
    page = client.get("/scans/new")
    data = {"csrf_token": hidden(page, "csrf_token")}
    if image is not None:
        data["photo"] = (image, "package.png")
    return client.post("/scans/new", data=data, content_type="multipart/form-data")


def test_demo_upload_confirm_activity(client, db):
    """From upload through confirmation, save once and retain the scan link."""
    assert b"No scans yet" in client.get("/scans/").data
    uploaded = upload(client, image_file())
    assert uploaded.status_code == 303
    scan = db.scans.find_one()
    assert scan["photo"] == {
        "width": 12,
        "height": 8,
        "size": len(image_file().getvalue()),
        "format": "PNG",
    }
    assert scan["engine"] == "demo"
    review = client.get(uploaded.location)
    assert b"Example scan result" in review.data
    assert f"value=\"{scan['dates'][0]['date']}\"".encode() in review.data
    form = {**FOOD, "csrf_token": hidden(review, "csrf_token"), "scan": str(ObjectId())}
    invalid = client.post(uploaded.location, data={**form, "date": ""})
    assert invalid.status_code == 400 and b"Plain Yogurt" in invalid.data
    assert client.post(uploaded.location, data=form).status_code == 303
    assert (
        client.post(uploaded.location, data={**form, "name": "Duplicate"}).status_code
        == 303
    )
    (item,) = repository.find(db)
    assert item["name"] == "Plain Yogurt" and item["scan"] == str(scan["_id"])
    assert item["date"] == FOOD["date"]
    activity = client.get("/scans/")
    assert b"BEST BY" in activity.data and b"Demo" in activity.data


@pytest.mark.parametrize(
    ("photo", "message"),
    [
        (None, b"choose a JPEG or PNG"),
        (b"", b"photo is empty"),
        (b"invalid", b"readable JPEG or PNG"),
        (b"x" * 10_000_001, b"Photo is too large"),
    ],
)
def test_bad_upload_has_manual_fallback(client, db, photo, message):
    """Bad or oversized uploads never create scan records."""
    response = upload(client, BytesIO(photo) if photo is not None else None)
    assert response.status_code == (413 if b"too large" in message else 400)
    assert message in response.data
    assert db.scans.count_documents({}) == 0


@pytest.mark.parametrize(
    ("dates", "problems", "message"),
    [
        ([], ["no_text", "no_date"], b"No date could be read"),
        ([{**DATE, "label": "made"}], [], b"Production or packaging date"),
        (
            [DATE, {**DATE, "date": "2026-03-12"}],
            ["swap"],
            b"month and day are ambiguous",
        ),
    ],
)
def test_scan_review_edge_cases(client, db, dates, problems, message):
    """No date, a production date, or ambiguity must leave the form date empty."""
    record = db.scans.insert_one(
        {
            "time": datetime.now(timezone.utc),
            "status": "done",
            "text": "<script>not HTML</script>" if dates else "",
            "dates": dates,
            "problems": problems,
        }
    )
    response = client.get(f"/scans/{record.inserted_id}/confirm")
    assert response.status_code == 200
    assert message in response.data
    assert b'<input id="food-date" type="date" name="date" value=""' in response.data
    assert b"<script>not HTML</script>" not in response.data
    assert response.data.count(b">Use date<") == (2 if "swap" in problems else 0)


def test_real_ml_contract(client, db, app, monkeypatch):
    """POST JPEG bytes to A and read the resulting scan from shared storage."""
    app.config.update(MOCK_OCR=False, ML_URL="http://ml:8000/")
    saved = db.scans.insert_one(
        {
            "time": datetime.now(timezone.utc),
            "status": "done",
            "text": "BEST",
            "dates": [DATE],
            "problems": [],
            "engine": "rapidocr",
        }
    )
    reply = Mock(status_code=200)
    reply.json.return_value = {"id": str(saved.inserted_id), "dates": [DATE]}
    post = Mock(return_value=reply)
    monkeypatch.setattr(service.requests, "post", post)
    jpeg = image_file("JPEG")
    expected_photo = jpeg.getvalue()
    response = upload(client, jpeg)
    post.assert_called_once_with(
        "http://ml:8000/scan",
        files={"photo": ("package.jpg", expected_photo, "image/jpeg")},
        timeout=30,
        allow_redirects=False,
    )
    assert response.status_code == 303
    assert b"2026-12-03" in client.get(response.location).data
    assert b"BEST" in client.get("/scans/").data
    assert db.scans.count_documents({}) == 1


@pytest.mark.parametrize(
    "failure", ["timeout", "http", "json", "invalid-id", "missing-record"]
)
def test_ml_failure(client, app, monkeypatch, failure):
    """A service failure lets users continue with manual entry."""
    app.config["MOCK_OCR"] = False
    response = Mock(status_code=500 if failure == "http" else 200)
    response.json.return_value = {
        "id": "invalid" if failure == "invalid-id" else str(ObjectId())
    }
    if failure == "json":
        response.json.side_effect = ValueError("invalid JSON")
    post = Mock(return_value=response)
    if failure == "timeout":
        post.side_effect = requests.Timeout("timeout")
    monkeypatch.setattr(service.requests, "post", post)
    page = upload(client, image_file())
    assert page.status_code == 503
    assert b"temporarily unavailable" in page.data
    assert b"/foods/new" in page.data


def test_failed_scan_activity(client, db):
    """Failed scans are visible but cannot be used for automatic entry."""
    saved = db.scans.insert_one(
        {
            "time": datetime.now(timezone.utc),
            "status": "failed",
            "text": "",
            "dates": [],
            "problems": [],
            "error": "Unreadable package",
        }
    )
    assert b"Unreadable package" in client.get("/scans/").data
    assert client.get(f"/scans/{saved.inserted_id}/confirm").status_code == 404
    assert client.get("/scans/bad/confirm").status_code == 404


def test_database_unavailable(client, monkeypatch):
    """Return a user-facing status page when the shared database is down."""
    monkeypatch.setattr(
        repository, "find", Mock(side_effect=ServerSelectionTimeoutError)
    )
    response = client.get("/foods/")
    assert response.status_code == 503
    assert b"Database unavailable" in response.data

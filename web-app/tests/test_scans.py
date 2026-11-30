"""Test photo handling, scan review, and the ML service contract."""

from datetime import date, datetime, timedelta, timezone
from io import BytesIO
from unittest.mock import Mock

import pytest
import requests
from bson import ObjectId
from PIL import Image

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


def test_scan_activity(client, db):
    """Show an empty state and the text of a stored scan."""
    assert b"No scans yet" in client.get("/scans/").data
    db.scans.insert_one(
        {
            "time": datetime.now(timezone.utc),
            "status": "done",
            "text": "BEST BY tomorrow",
            "dates": [],
            "problems": [],
        }
    )
    assert b"BEST BY tomorrow" in client.get("/scans/").data


@pytest.mark.parametrize("image_format", ["JPEG", "PNG"])
def test_demo_upload_opens_review(client, db, image_format):
    """A valid file opens a prefilled confirmation form before any inventory write."""
    uploaded = upload(client, image_file(image_format))
    assert uploaded.status_code == 303
    scan = db.scans.find_one()
    assert uploaded.location == f"/scans/{scan['_id']}/confirm"
    assert scan["photo"]["format"] == image_format
    assert scan["engine"] == "demo"
    assert scan["photo"]["width"] == 12
    assert scan["photo"]["height"] == 8
    review = client.get(uploaded.location)
    assert review.status_code == 200 and b"Example scan result" in review.data
    date_field = f'name="date" value="{scan["dates"][0]["date"]}"'
    assert date_field.encode() in review.data
    assert not list(repository.find(db))
    assert b"BEST BY" in client.get("/scans/").data


def test_confirmation_keeps_edits_and_saves_once(client, db):
    """Validate the draft, store its edited date once, and retain the original scan."""
    page_url = upload(client, image_file()).location
    page = client.get(page_url)
    scan = db.scans.find_one()
    detected = scan["dates"][0]["date"]
    edited = (date.fromisoformat(detected) + timedelta(days=1)).isoformat()
    form = {**FOOD, "date": edited, "csrf_token": hidden(page, "csrf_token")}

    invalid = client.post(page_url, data={**form, "date": ""})
    assert invalid.status_code == 400 and FOOD["name"].encode() in invalid.data
    assert not list(repository.find(db))

    saved = client.post(page_url, data=form)
    assert saved.status_code == 303 and saved.location == "/foods/"
    assert client.post(page_url, data={**form, "name": "Retry"}).status_code == 303
    (food,) = repository.find(db)
    assert food["name"] == FOOD["name"] and food["date"] == edited
    assert food["scan"] == str(scan["_id"])
    assert detected.encode() in client.get("/scans/").data


def test_failed_scan_cannot_be_confirmed(client, db):
    """A failed scan cannot open a review or create an inventory record."""
    failed = db.scans.insert_one({"status": "failed"})
    page_url = f"/scans/{failed.inserted_id}/confirm"
    assert client.get(page_url).status_code == 404
    assert not list(repository.find(db))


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


def test_inventory_photo_link_opens_upload_form(client):
    """The existing inventory link now opens uploads and retains manual entry."""
    inventory = client.get("/", follow_redirects=True)
    assert inventory.status_code == 200 and b'href="/scans/new"' in inventory.data
    page = client.get("/scans/new")
    assert page.status_code == 200
    assert b'type="file" name="photo"' in page.data
    assert b'href="/foods/new"' in page.data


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
def test_ml_failure(client, db, app, monkeypatch, failure):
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
    assert db.scans.count_documents({}) == 0

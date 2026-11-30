"""Test photo handling, scan review, and the ML service contract."""

from datetime import datetime, timezone
from io import BytesIO

import pytest
from PIL import Image

from tests.helpers import hidden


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
def test_demo_upload_opens_activity(client, db, image_format):
    """A valid file creates a demo record that appears in the activity view."""
    uploaded = upload(client, image_file(image_format))
    assert uploaded.status_code == 303
    scan = db.scans.find_one()
    assert uploaded.location == "/scans/"
    assert scan["photo"]["format"] == image_format
    assert scan["engine"] == "demo"
    assert scan["photo"]["width"] == 12
    assert scan["photo"]["height"] == 8
    assert b"BEST BY" in client.get(uploaded.location).data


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


def test_upload_without_demo_offers_manual_entry(client, app, db):
    """A disabled demo must not create a scan when real OCR is not integrated yet."""
    app.config["MOCK_OCR"] = False
    result = upload(client, image_file())
    assert result.status_code == 503
    assert b'href="/foods/new"' in result.data
    assert db.scans.count_documents({}) == 0

"""Test scan activity."""

from datetime import datetime, timezone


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


def test_inventory_photo_link_opens_manual_entry(client):
    """The inventory page links to a usable entry form before uploads are enabled."""
    inventory = client.get("/", follow_redirects=True)
    assert inventory.status_code == 200
    assert b'href="/scans/new"' in inventory.data
    page = client.get("/scans/new", follow_redirects=True)
    assert page.request.path == "/foods/new"
    assert page.status_code == 200 and b"Photo upload is coming soon" in page.data

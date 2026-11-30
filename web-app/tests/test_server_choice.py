"""Exercise the server-rendered candidate picker before saving any food."""

from datetime import datetime, timezone

import pytest

from inventory import repository
from tests.helpers import FOOD, hidden


@pytest.fixture(name="review_url")
def candidate_review_url(db):
    """Mix production and expiry dates so indexes must refer to the display list."""
    scan = db.scans.insert_one(
        {
            "time": datetime.now(timezone.utc),
            "status": "done",
            "text": "MFG 05/01  BEST BY 05/12",
            "dates": [
                {"date": "2026-05-01", "label": "made", "raw": "05/01"},
                {"date": "2026-05-12", "label": "best", "raw": "05/12"},
            ],
            "problems": ["many"],
        }
    )
    return f"/scans/{scan.inserted_id}/confirm"


def test_pick_keeps_unsaved_food_fields(client, db, review_url):
    """Selecting a date redisplays the draft even when the food is incomplete."""
    page = client.get(review_url)
    assert b'form="review-food"' in page.data
    form = {
        **FOOD,
        "name": "Yogurt in green box",
        "date": "",
        "pick_date": "1",
        "csrf_token": hidden(page, "csrf_token"),
    }
    picked = client.post(review_url, data=form)
    assert picked.status_code == 200
    assert b"Yogurt in green box" in picked.data
    assert b'value="2026-05-12"' in picked.data
    assert not list(repository.find(db))

    del form["pick_date"]
    form.update(date="2026-05-12", csrf_token=hidden(picked, "csrf_token"))
    assert client.post(review_url, data=form).status_code == 303
    (food,) = repository.find(db)
    assert food["date"] == "2026-05-12"


@pytest.mark.parametrize("choice", ["0", "-1", "2", "", "other"])
def test_invalid_pick_cannot_write_inventory(client, db, review_url, choice):
    """A production date and indexes outside the displayed options are rejected."""
    page = client.get(review_url)
    response = client.post(
        review_url,
        data={**FOOD, "pick_date": choice, "csrf_token": hidden(page, "csrf_token")},
    )
    assert response.status_code == 400
    assert b"Choose one of the suggested expiry dates" in response.data
    assert b"Plain Yogurt" in response.data
    assert not list(repository.find(db))

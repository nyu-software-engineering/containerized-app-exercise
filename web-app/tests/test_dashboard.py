"""Test the monthly spending dashboard."""

import re
from unittest.mock import Mock

from pymongo.errors import PyMongoError

from app import create_app


def test_dashboard_groups_receipts_by_month():
    """Show the correct total for each month and skip incomplete receipts."""
    collection = Mock()
    collection.find.return_value = [
        {"date": "2026-12-01", "total_cents": 325},
        {"date": "2026-11-02", "total_cents": 1240},
        {"date": "2026-11-17", "total_cents": 760},
        {"date": "2026-11-20"},
        {"date": "2026-11-31", "total_cents": 500},
    ]
    client = create_app({"TESTING": True}, collection=collection).test_client()

    response = client.get("/dashboard")

    assert response.status_code == 200
    html = response.get_data(as_text=True)
    rows = re.findall(r"<td>([^<]+)</td>\s*<td>([^<]+)</td>", html)
    assert rows == [("2026-11", "$20.00"), ("2026-12", "$3.25")]


def test_dashboard_with_no_receipts():
    """Show the empty state when there are no saved receipts."""
    collection = Mock()
    collection.find.return_value = []
    client = create_app({"TESTING": True}, collection=collection).test_client()

    response = client.get("/dashboard")

    assert response.status_code == 200
    assert "No saved receipts yet." in response.get_data(as_text=True)


def test_dashboard_when_database_is_unavailable():
    """Show a readable error when MongoDB is unavailable."""
    collection = Mock()
    collection.find.side_effect = PyMongoError("Database unavailable")
    client = create_app({"TESTING": True}, collection=collection).test_client()

    response = client.get("/dashboard")

    assert response.status_code == 503
    assert "Could not load receipts." in response.get_data(as_text=True)

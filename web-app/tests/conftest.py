"""Fixtures for Flask's test client and an isolated database."""

import mongomock
import pytest

from app import create_app


@pytest.fixture
def app():
    """Create a fresh application and store for each test."""
    return create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "test-only",
            "DATABASE": mongomock.MongoClient().expirymate_test,
            "MOCK_OCR": True,
        }
    )


@pytest.fixture
def db(app):  # pylint: disable=redefined-outer-name
    """Expose the same database used by the application."""
    return app.extensions["expirymate_db"]

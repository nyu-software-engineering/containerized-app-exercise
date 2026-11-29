"""Tests for the MongoDB connection."""

import mongomock

from main import connect_to_database


def test_connect_to_database(monkeypatch):
    """Test that the client connects to the TACTILE database"""
    monkeypatch.setattr("main.pymongo.MongoClient", mongomock.MongoClient)

    client, database = connect_to_database()

    assert database.name == "tactile"
    assert client is not None

    client.close()

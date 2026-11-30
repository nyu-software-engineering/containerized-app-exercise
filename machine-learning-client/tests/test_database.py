"""Tests for the machine learning client's MongoDB storage."""

from io import BytesIO
from unittest.mock import patch

import cv2
import numpy as np
from pymongo.errors import PyMongoError

import database
from client import app


def test_get_collection_connects_on_first_use():
    """Check that a client is created when none exists."""
    database.set_client(None)

    assert database.get_collection().name == "recognitions"


def test_build_record():
    """Check the metadata recorded for an analyzed image."""
    image = np.zeros((480, 640, 3), dtype=np.uint8)

    record = database.build_record("fist", image, 1234, 12.345)

    assert record["gesture"] == "fist"
    assert record["hand_detected"] is True
    assert (record["width"], record["height"]) == (640, 480)
    assert record["size_bytes"] == 1234
    assert record["processing_ms"] == 12.3


def test_save_recognition(mongo):
    """Check that a record is stored."""
    assert database.save_recognition({"gesture": "fist"}) is True
    assert mongo.count_documents({"gesture": "fist"}) == 1


def test_save_recognition_database_unavailable():
    """Check that a failed save does not raise."""
    with patch("database.get_collection", side_effect=PyMongoError("down")):
        assert database.save_recognition({"gesture": "fist"}) is False


def test_recognize_stores_result(mongo):
    """Check that the API saves every recognition."""
    image = np.zeros((480, 640, 3), dtype=np.uint8)

    # pylint: disable-next=no-member
    _, encoded_image = cv2.imencode(".jpg", image)
    data = {"image": (BytesIO(encoded_image.tobytes()), "test.jpg")}

    with app.test_client() as client:
        client.post("/recognize", data=data)

    stored = mongo.find_one()

    assert stored["gesture"] == "no_hand"
    assert stored["hand_detected"] is False

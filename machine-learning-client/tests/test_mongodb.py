"""tests using a real mongodb server"""

import os
from io import BytesIO
from uuid import uuid4

import pytest
from bson import ObjectId
from pymongo import MongoClient

from server import create_app

pytestmark = pytest.mark.skipif(
    not os.getenv("TEST_MONGO_URI"), reason="set TEST_MONGO_URI to run"
)


@pytest.fixture(name="mongo_scans")
def create_test_collection():
    """create an isolated test database"""
    mongo = MongoClient(os.environ["TEST_MONGO_URI"], serverSelectionTimeoutMS=5000)
    database_name = f"ml_client_test_{uuid4().hex}"
    scans = mongo[database_name].scans

    yield scans

    # remove test database
    mongo.drop_database(database_name)
    mongo.close()


def test_saves_image(kitchen_model, mongo_scans, photo):
    """check the saved photo"""
    client = create_app(kitchen_model, mongo_scans).test_client()

    response = client.post("/detect", data={"image": (BytesIO(photo), "fridge.jpg")})

    assert response.status_code == 200

    scan_id = ObjectId(response.get_json()["scan_id"])
    scan = mongo_scans.find_one({"_id": scan_id})

    assert scan["image"] == photo


def test_saves_detections(kitchen_model, mongo_scans, photo):
    """check the saved results"""
    client = create_app(kitchen_model, mongo_scans).test_client()

    response = client.post("/detect", data={"image": (BytesIO(photo), "fridge.jpg")})

    assert response.status_code == 200

    body = response.get_json()
    scan = mongo_scans.find_one({"_id": ObjectId(body["scan_id"])})

    assert set(scan) == {"_id", "image", "detections"}
    assert scan["detections"] == body["detections"]

    names = []
    for detection in scan["detections"]:
        names.append(detection["name"])

    assert "apple" in names

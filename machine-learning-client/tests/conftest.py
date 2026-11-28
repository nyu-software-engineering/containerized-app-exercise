"""shared test fixtures"""

from pathlib import Path

import mongomock
import pytest

from model import load_model
from server import create_app


@pytest.fixture(scope="session", name="kitchen_model")
def load_kitchen_model():
    """load the model once"""
    return load_model()


@pytest.fixture(name="scans")
def create_scans():
    """provide an empty collection"""
    return mongomock.MongoClient().fridge.scans


@pytest.fixture(name="client")
def create_client(kitchen_model, scans):
    """create a test client"""
    return create_app(kitchen_model, scans).test_client()


@pytest.fixture(scope="session", name="image_dir")
def locate_images():
    """locate the test images"""
    return Path(__file__).with_name("images")


@pytest.fixture(scope="session", name="photo")
def load_photo(image_dir):
    """read the sample photo"""
    return (image_dir / "015011cc-fruit_109.jpg").read_bytes()

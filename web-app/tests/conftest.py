import mongomock
import pytest
from mongomock.gridfs import enable_gridfs_integration

from app import create_app

enable_gridfs_integration()


@pytest.fixture
def app():
    return create_app({"TESTING": True}, mongo_client=mongomock.MongoClient())

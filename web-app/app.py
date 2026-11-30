import os
from flask import Flask
import gridfs
from pymongo import MongoClient

from pages import pages
from api import api


def create_app(test_config=None, mongo_client=None):
    """Build and configure flask application and mongodb mock client for testing"""

    app = Flask(__name__)

    app.config.from_mapping(
        MONGO_URI=os.environ.get("MONGO_URI", "mongodb://localhost:27017"),
        MONGO_DB=os.environ.get("MONGO_DB_NAME", "filler_word_coach"),
        MAX_CONTENT_LENGTH=16 * 1024 * 1024,  # 16 MB limit for file uploads
    )

    if test_config:
        app.config.update(test_config)

    # Initialize MongoDB client
    client = mongo_client or MongoClient(app.config["MONGO_URI"])
    app.db = client[app.config["MONGO_DB"]]
    app.fs = gridfs.GridFS(app.db)

    app.register_blueprint(pages)
    app.register_blueprint(api)

    @app.errorhandler(413)
    def too_large(_error):
        return {"error": "File is too large. (max 16 MB)"}, 413

    return app

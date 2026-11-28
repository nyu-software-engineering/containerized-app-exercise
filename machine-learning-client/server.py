"""receive photos and save ingredient detections"""

import os
from io import BytesIO

from flask import Flask, jsonify, request
from PIL import UnidentifiedImageError
from pymongo import MongoClient
from pymongo.errors import PyMongoError

from model import detect_ingredients, load_model


def create_app(model=None, scans=None):
    """create the image detection service"""
    if model is None:
        model = load_model()

    if scans is None:
        client = MongoClient(
            os.environ.get("MONGO_URI", "mongodb://localhost:27017"),
            serverSelectionTimeoutMS=5000,
        )
        scans = client["fridge"]["scans"]

    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

    @app.errorhandler(413)
    def reject_large_upload(_error):
        """reject uploads larger than the limit"""
        return jsonify({"error": "image is too large"}), 413

    @app.post("/detect")
    def scan_photo():
        """detect ingredients in an uploaded photo"""
        image = request.files.get("image")

        if image is None or not image.filename:
            return jsonify({"error": "an image is required"}), 400

        image_bytes = image.stream.read()

        try:
            detections = detect_ingredients(model, BytesIO(image_bytes))
        except (UnidentifiedImageError, OSError, ValueError):
            return jsonify({"error": "invalid image"}), 400

        scan = {
            "image": image_bytes,
            "detections": detections,
        }

        try:
            result = scans.insert_one(scan)
        except PyMongoError:
            return jsonify({"error": "could not save scan"}), 503

        return jsonify({"scan_id": str(result.inserted_id), "detections": detections})

    return app

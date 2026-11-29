"""Flask pages for receipt upload and preview."""

import os

import requests
from flask import Flask, jsonify, render_template, request

app = Flask(__name__)
app.config.update(
    MAX_CONTENT_LENGTH=5_000_000,
    OCR_URL=os.environ.get("OCR_URL", "http://127.0.0.1:8001/ocr"),
)


@app.get("/")
def upload_receipt():
    """Render the receipt upload and preview page."""
    return render_template("upload.html")


@app.errorhandler(413)
def image_too_large(_error):
    """Return a readable error when an upload exceeds the limit."""
    return jsonify(error="The image exceeds 5 MB."), 413


@app.post("/api/receipts/scan")
def scan_receipt():
    """Forward raw image bytes and return the OCR result."""
    if request.mimetype not in {"image/png", "image/jpeg"}:
        return jsonify(error="Choose a PNG or JPEG image."), 415

    image = request.get_data()
    if not image:
        return jsonify(error="Choose a receipt image first."), 400

    try:
        with requests.post(
            app.config["OCR_URL"],
            data=image,
            headers={"Content-Type": request.mimetype},
            timeout=(3, 40),
            allow_redirects=False,
        ) as response:
            payload = response.json()
            if not isinstance(payload, dict):
                raise ValueError("Expected a JSON object")
            status = response.status_code
    except requests.exceptions.Timeout:
        return jsonify(error="Scanning timed out. Please try again."), 504
    except ValueError:
        return jsonify(error="The OCR service returned an invalid response."), 502
    except requests.exceptions.RequestException:
        return jsonify(error="The OCR service is unavailable."), 503

    return jsonify(payload), status


@app.get("/dashboard")
def expense_dashboard():
    """Render the expense dashboard."""
    return render_template("dashboard.html")

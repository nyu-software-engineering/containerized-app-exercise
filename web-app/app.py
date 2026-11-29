"""Flask pages for receipt upload and the expense dashboard."""

from flask import Flask, render_template

app = Flask(__name__)


@app.get("/")
def upload_receipt():
    """Render the receipt upload and preview page."""
    return render_template("upload.html")


@app.get("/dashboard")
def expense_dashboard():
    """Render the expense dashboard."""
    return render_template("dashboard.html")
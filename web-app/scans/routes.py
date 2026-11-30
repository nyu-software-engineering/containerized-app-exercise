"""Photo submission and scan activity."""

from flask import Blueprint, current_app, redirect, render_template, request, url_for

from inventory.routes import get_db
from scans import service
from scans.activity_report import report_row

scans = Blueprint("scans", __name__, url_prefix="/scans")


@scans.route("/new", methods=["GET", "POST"])
def capture():
    """Accept a camera photo or existing image and start recognition."""
    if request.method == "GET":
        return render_template("capture.html")
    try:
        _, photo = service.validate_photo(request.files.get("photo"))
    except ValueError as error:
        return render_template("capture.html", error=str(error)), 400

    if not current_app.config["MOCK_OCR"]:
        return (
            render_template(
                "capture.html", error="Enable demo OCR or add food manually."
            ),
            503,
        )
    service.create_demo_scan(get_db(), photo)
    return redirect(url_for("scans.activity"), code=303)


@scans.get("/")
def activity():
    """Show the newest scan records first."""
    records = service.recent_scans(get_db())
    return render_template("scans.html", records=[report_row(r) for r in records])

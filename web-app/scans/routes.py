"""Photo submission, scan confirmation and the ML activity page."""

from flask import (
    Blueprint,
    abort,
    current_app,
    redirect,
    render_template,
    request,
    url_for,
)

from inventory import repository
from inventory.routes import get_db, save_new_food
from scans import service
from scans.activity_report import report_row

scans = Blueprint("scans", __name__, url_prefix="/scans")
MESSAGES = {
    "no_text": "No text could be read from the photo.",
    "no_date": "No date could be read. Enter it below or try another photo.",
    "many": "More than one date was found. Check which date you want to track.",
    "no_year": "The year was estimated. Check it against the package.",
    "no_day": "The day was estimated as the last day of the month.",
    "swap": "The month and day are ambiguous. Choose the date printed on the package.",
    "bad_date": "Some of the detected dates are invalid.",
    "blurry": "Some text was unclear. Check the package before saving.",
}
UNAVAILABLE = "The recognition service is temporarily unavailable. Try again or add food manually."


@scans.route("/new", methods=["GET", "POST"])
def capture():
    """Accept a camera photo or existing image and start recognition."""
    if request.method == "GET":
        return render_template("capture.html")
    try:
        content, photo = service.validate_photo(request.files.get("photo"))
    except ValueError as error:
        return render_template("capture.html", error=str(error)), 400

    db = get_db()
    if current_app.config["MOCK_OCR"]:
        scan_id = service.create_demo_scan(db, photo)
    else:
        try:
            scan_id = service.scan_with_ml(
                current_app.config["ML_URL"], content, photo["format"]
            )
        except service.ScanUnavailable as error:
            current_app.logger.warning("OCR unavailable: %s", error)
            return render_template("capture.html", error=UNAVAILABLE), 503
        if service.get_scan(db, scan_id) is None:
            current_app.logger.warning("ML did not store scan %s", scan_id)
            return render_template("capture.html", error=UNAVAILABLE), 503
    return redirect(url_for("scans.confirm", scan_id=scan_id), code=303)


@scans.route("/<scan_id>/confirm", methods=["GET", "POST"])
def confirm(scan_id):
    """Show OCR candidates and save only the fields confirmed by the user."""
    db = get_db()
    scan = service.get_scan(db, scan_id)
    if scan is None or scan["status"] != "done":
        abort(
            404, "This scan could not be found. Take a new photo or add food manually."
        )
    candidates = [item for item in scan["dates"] if item["label"] in repository.LABELS]
    values = candidates[0] if len(candidates) == 1 else {}
    error = None
    if request.method == "POST":
        values = request.form.to_dict()
        values["scan"] = str(scan["_id"])
        try:
            return save_new_food(values, request_id=values["scan"])
        except ValueError as failure:
            error = str(failure)

    return render_template(
        "confirm.html",
        scan=scan,
        candidates=candidates,
        values=values,
        error=error,
        messages=MESSAGES,
    ), (400 if error else 200)


@scans.get("/")
def activity():
    """Show the newest scan records first."""
    records = service.recent_scans(get_db())
    return render_template("scans.html", records=[report_row(r) for r in records])

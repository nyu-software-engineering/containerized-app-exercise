"""Capture Page"""

from flask import render_template


# def top_scans(db, messiest=False, limit=10):
#     """Return finished scans by score, cleanest first unless messiest is set."""
#     order = -1 if messiest else 1
#     return list(db.scans.find({"status": "done"}).sort("score", order).limit(limit))


def register_capture(app, db):
    """Add the capture page to the app."""

    @app.route("/capture")
    def capture():
        return render_template(
            "capture.html",
        )

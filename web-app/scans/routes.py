"""Scan activity views."""

from flask import Blueprint, flash, redirect, render_template, url_for

from inventory.routes import get_db
from scans import service
from scans.activity_report import report_row

scans = Blueprint("scans", __name__, url_prefix="/scans")


@scans.get("/")
def activity():
    """Show the newest scan records first."""
    records = service.recent_scans(get_db())
    return render_template("scans.html", records=[report_row(r) for r in records])


@scans.get("/new")
def capture():
    """Keep the inventory photo link usable until uploads are enabled."""
    flash("Photo upload is coming soon. You can enter the food details here.", "info")
    return redirect(url_for("inventory.create"))

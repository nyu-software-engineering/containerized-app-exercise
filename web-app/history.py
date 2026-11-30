"""History page showing a user's past desk scans."""

from flask import redirect, render_template, session


def user_scans(db, username):
    """Return a user's finished scans, newest first."""
    return list(
        db.scans.find({"user": username, "status": "done"}).sort("created_at", -1)
    )


def score_stats(scans):
    """Return the average, cleanest score and total for a list of scans."""
    if not scans:
        return None
    scores = [scan["score"] for scan in scans]
    return {
        "average": round(sum(scores) / len(scores)),
        "best": min(scores),
        "total": len(scores),
    }


def register_history(app, db):
    """Add the history page to the app."""

    @app.route("/history")
    def history():
        username = session.get("user")
        if username is None:
            return redirect("/login")
        scans = user_scans(db, username)
        oldest_first = list(reversed(scans))
        return render_template(
            "history.html",
            username=username,
            scans=scans,
            stats=score_stats(scans),
            chart_labels=[
                scan["created_at"].strftime("%b %d") for scan in oldest_first
            ],
            chart_scores=[scan["score"] for scan in oldest_first],
        )

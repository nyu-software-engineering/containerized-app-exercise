"""Stub Flask app for the subsystem"""

from flask import Flask, render_template
from database import list_recordings

app = Flask(__name__)


@app.route("/")
def index():
    """Return a Hello World message"""
    return render_template("index.html")


@app.route("/record")
def record():
    """Show the microphone recorder."""
    return render_template("record.html")

@app.route("/stats")
def stats():
    """Show statistics across past recordings."""
    recordings = list_recordings()
    num_recordings = len(recordings)
    done_recordings = []
    for rec in recordings:
        if rec.get("status") == "done":
            if rec.get("stats") is not None:
                done_recordings.append(rec)

    durations = []
    loudness_vals = []
    max_loudness_vals = []
    rec_dates = []
    avg_loudness_chart = []
    max_loudness_chart = []
    recs_per_day = {}
    for rec in done_recordings:
        stats = rec["stats"]
        if "duration_sec" in stats:
            durations.append(stats["duration_sec"])
        if "avg_loudness_db" in stats:
            loudness_vals.append(stats["avg_loudness_db"])
        if "max_loudness_db" in stats:
            max_loudness_vals.append(stats["max_loudness_db"])

        if rec.get("created_at") is not None:
            date = rec["created_at"].strftime("%m/%d")
            if date in recs_per_day:
                recs_per_day[date] += 1
            else:
                recs_per_day[date] = 1
            if "avg_loudness_db" in stats:
                if "max_loudness_db" in stats:
                    rec_dates.append(rec["created_at"].strftime("%m/%d"))
                    avg_loudness_chart.append(stats["avg_loudness_db"])
                    max_loudness_chart.append(stats["max_loudness_db"])
    recs_day_dates = list(recs_per_day.keys())
    recs_day_counts = list(recs_per_day.values())

    if len(durations) > 0:
        avg_duration = sum(durations)/len(durations)
    else:
        avg_duration = 0
    if len(loudness_vals) > 0:
        avg_loudness = sum(loudness_vals)/len(loudness_vals)
    else:
        avg_loudness = 0
    if len(max_loudness_vals) > 0:
        maximum_loudness = max(max_loudness_vals)
    else:
        maximum_loudness = 0
    
    return render_template(
    "stats.html",
    num_recordings=num_recordings,
    avg_duration=avg_duration,
    avg_loudness=avg_loudness,
    maximum_loudness=maximum_loudness,
    recording_dates=rec_dates,
    avg_loudness_chart=avg_loudness_chart,
    max_loudness_chart=max_loudness_chart,
    recs_day_dates=recs_day_dates,
    recs_day_counts=recs_day_counts,
    )


if __name__ == "__main__":  # pragma: no cover
    app.run(host="0.0.0.0", port=5000)

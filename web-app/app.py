"""Flask web app for TACTILE."""

import os
import re
import pymongo
import gridfs
from dotenv import load_dotenv
from flask import Flask, render_template, request, redirect, url_for, abort, Response
from bson.objectid import ObjectId
from bson.errors import InvalidId
import flask_login
from werkzeug.security import generate_password_hash, check_password_hash
from pymongo.errors import DuplicateKeyError
from pymongo.database import Database

load_dotenv()

connection = pymongo.MongoClient(os.getenv("MONGO_URI"))

app = Flask(__name__)

app.secret_key = os.getenv("SECRET_KEY")

db = connection[os.getenv("MONGO_DBNAME")]

fs = gridfs.GridFS(db) if isinstance(db, Database) else None

users = db.users
users.create_index("email", unique=True)

login_manager = flask_login.LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"


class User(flask_login.UserMixin):
    """A logged in user, built from a document in the users collection."""

    def __init__(self, data):
        self.id = str(data["_id"])
        self.username = data["username"]
        self.email = data["email"]


@login_manager.user_loader
def load_user(user_id):
    """Look up the user stored in the session."""
    try:
        data = users.find_one({"_id": ObjectId(user_id)})
    except InvalidId:
        return None

    if data is None:
        return None

    return User(data)


@app.route("/")
def index():
    """Send visitors to the login page."""
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    """Show the login form and log the user in."""
    if request.method == "POST":
        username = request.form["username"].strip().lower()
        password = request.form["password"]

        data = db.users.find_one({"username": username})

        if data and check_password_hash(data["password_hash"], password):
            flask_login.login_user(User(data))
            return redirect(url_for("home"))

        return render_template("login.html", error="incorrect username or password")

    return render_template("login.html")


@app.route("/signup", methods=["GET", "POST"])
def signup():
    """Show the signup form and create a new user."""
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]
        username = request.form["username"]

        if not username or not email or not password:
            return render_template("signup.html", error="missing fields")

        if len(password) < 8:
            return render_template(
                "signup.html", error="password must be 8 characters at least"
            )

        try:
            db.users.insert_one(
                {
                    "username": username.strip().lower(),
                    "email": email,
                    "password_hash": generate_password_hash(password),
                }
            )

            return redirect(url_for("login"))

        except DuplicateKeyError:
            return render_template("signup.html", error="user already exists")

    return render_template("signup.html")


@app.route("/home")
@flask_login.login_required
def home():
    """Show the user's sounds and saved compositions."""
    user_id = flask_login.current_user.id

    sounds = list(db.sounds.find({"user_id": user_id}).sort("created_at", -1))

    compositions = list(db.compositions.find({"user_id": user_id}).sort("_id", -1))

    return render_template(
        "home.html",
        username=flask_login.current_user.username,
        sounds=sounds,
        compositions=compositions,
    )


@app.route("/sounds/add", methods=["POST", "GET"])
@flask_login.login_required
def add_sound():
    """Upload a sound snippet file"""
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        instrument = request.form.get("instrument", "").strip()
        material = request.form.get("material", "").strip()
        genre = request.form.get("genre", "ambient").strip()
        file = request.files.get("audio_file")

        if not name:
            return redirect(url_for("home"))

        audio_file_id = None
        if file and file.filename and fs is not None:
            audio_file_id = fs.put(
                file.read(),
                filename=file.filename,
                content_type=file.mimetype,
                metadata={
                    "user_id": flask_login.current_user.id,
                },
            )

        db.sounds.insert_one(
            {
                "user_id": flask_login.current_user.id,
                "name": name,
                "material": material,
                "instrument": instrument,
                "genre": genre,
                "audio_file_id": audio_file_id,
                "processing_status": "pending",
            }
        )

        return redirect(url_for("home"))

    return render_template("add_sound.html")


@app.route("/sounds/<sound_id>")
@flask_login.login_required
def sound_detail(sound_id):
    """Show one of the logged-in user's sounds."""
    try:
        sound = db.sounds.find_one(
            {"_id": ObjectId(sound_id), "user_id": flask_login.current_user.id}
        )
    except InvalidId:
        abort(404)

    if sound is None:
        abort(404)

    return render_template("sound.html", sound=sound)


@app.route("/sounds/<sound_id>/edit", methods=["GET", "POST"])
@flask_login.login_required
def edit_sound(sound_id):
    """Allow users to edit their own sounds."""
    if not ObjectId.is_valid(sound_id):
        abort(404)

    query = {"_id": ObjectId(sound_id), "user_id": flask_login.current_user.id}
    sound = db.sounds.find_one(query)

    if not sound:
        abort(404)

    if request.method == "POST":
        updates = {
            "name": request.form.get("name", "").strip(),
            "material": request.form.get("material", "").strip(),
            "genre": request.form.get("genre", sound.get("genre", "ambient")).strip(),
            "instrument": request.form.get("instrument", "").strip(),
            "volume": request.form.get("volume", sound.get("volume", 100), type=int),
            "playback_speed": request.form.get(
                "playback_speed", sound.get("playback_speed", 1), type=float
            ),
            "pitch": request.form.get("pitch", sound.get("pitch", 0), type=int),
        }

        if not all(updates[key] for key in ("name", "material", "instrument")):
            return (
                render_template(
                    "edit_sound.html", sound=sound, error="All fields are required."
                ),
                400,
            )

        if not (
            0 <= updates["volume"] <= 100
            and 0.5 <= updates["playback_speed"] <= 2
            and -12 <= updates["pitch"] <= 12
        ):
            return (
                render_template(
                    "edit_sound.html", sound=sound, error="Invalid audio settings."
                ),
                400,
            )

        db.sounds.update_one(query, {"$set": updates})
        return redirect(url_for("sound_detail", sound_id=sound_id))

    return render_template("edit_sound.html", sound=sound)


@app.route("/sounds/<sound_id>/genre", methods=["POST"])
@flask_login.login_required
def update_genre(sound_id):
    """Update a sound's genre and queue it for reprocessing."""
    if not ObjectId.is_valid(sound_id):
        abort(404)

    query = {
        "_id": ObjectId(sound_id),
        "user_id": flask_login.current_user.id,
    }

    genre = request.form.get("genre", "").strip()
    allowed_genres = {"ambient", "lofi", "electronic", "experimental"}

    if genre not in allowed_genres:
        abort(400)

    result = db.sounds.update_one(
        query,
        {
            "$set": {
                "genre": genre,
                "processing_status": "pending",
            },
            "$unset": {
                "transformed_audio_file_id": "",
            },
        },
    )

    if result.matched_count == 0:
        abort(404)

    return redirect(url_for("sound_detail", sound_id=sound_id))


@app.route("/sounds/<sound_id>/audio")
@flask_login.login_required
def play_audio(sound_id):
    """Play the audio file."""
    try:
        sound = db.sounds.find_one(
            {"_id": ObjectId(sound_id), "user_id": flask_login.current_user.id}
        )
    except InvalidId:
        abort(404)
    if sound is None or not sound.get("audio_file_id"):
        abort(404)
    try:
        audio_file = fs.get(sound["audio_file_id"])
    except gridfs.errors.NoFile:
        abort(404)
    return Response(
        audio_file.read(),
        mimetype=audio_file.content_type or "application/octet-stream",
    )


@app.route("/sounds/<sound_id>/transformed-audio")
@flask_login.login_required
def play_transformed_audio(sound_id):
    """Play the transformed audio file."""
    try:
        sound = db.sounds.find_one(
            {"_id": ObjectId(sound_id), "user_id": flask_login.current_user.id}
        )
    except InvalidId:
        abort(404)

    if sound is None or not sound.get("transformed_audio_file_id"):
        abort(404)

    try:
        audio_file = fs.get(sound["transformed_audio_file_id"])
    except gridfs.errors.NoFile:
        abort(404)

    return Response(
        audio_file.read(),
        mimetype=audio_file.content_type or "audio/wav",
    )


@app.route("/search")
@flask_login.login_required
def search():
    """Search the user's sounds by name or material, and filter by instrument."""
    user_id = flask_login.current_user.id
    text = request.args.get("q", "").strip()
    instrument = request.args.get("instrument", "")

    query = {"user_id": user_id}
    if text:
        pattern = {"$regex": re.escape(text), "$options": "i"}
        query["$or"] = [{"name": pattern}, {"material": pattern}]
    if instrument:
        query["instrument.type"] = instrument

    sounds = list(db.sounds.find(query).sort("created_at", -1))
    instruments = sorted(db.sounds.distinct("instrument.type", {"user_id": user_id}))

    return render_template(
        "search.html",
        sounds=sounds,
        text=text,
        instrument=instrument,
        instruments=instruments,
    )


@app.route("/compositions/create", methods=["POST"])
@flask_login.login_required
def create_composition():
    """Save selected sounds as a composition."""

    sound_ids = request.form.getlist("sound_ids")

    if len(sound_ids) < 2:
        abort(400)

    try:
        object_ids = [ObjectId(sound_id) for sound_id in sound_ids]
    except InvalidId:
        abort(400)

    sounds = list(
        db.sounds.find(
            {
                "_id": {"$in": object_ids},
                "user_id": flask_login.current_user.id,
                "transformed_audio_file_id": {"$exists": True},
            }
        )
    )

    if len(sounds) != len(set(object_ids)):
        abort(404)

    name = request.form.get("name", "").strip()

    db.compositions.insert_one(
        {
            "user_id": flask_login.current_user.id,
            "name": name or "Untitled Composition",
            "sound_ids": object_ids,
            "processing_status": "pending",
        }
    )

    return redirect(url_for("home"))


@app.route("/compositions/<composition_id>")
@flask_login.login_required
def composition_detail(composition_id):
    """Show one of the logged-in user's compositions."""
    try:
        composition = db.compositions.find_one(
            {"_id": ObjectId(composition_id), "user_id": flask_login.current_user.id}
        )
    except InvalidId:
        abort(404)

    if composition is None:
        abort(404)

    return render_template("composition.html", composition=composition)


@app.route("/compositions/<composition_id>/audio")
@flask_login.login_required
def play_composition(composition_id):
    """Play the saved composition."""
    try:
        composition = db.compositions.find_one(
            {"_id": ObjectId(composition_id), "user_id": flask_login.current_user.id}
        )
    except InvalidId:
        abort(404)

    if composition is None or not composition.get("composition_audio_file_id"):
        abort(404)

    try:
        audio_file = fs.get(composition["composition_audio_file_id"])
    except gridfs.errors.NoFile:
        abort(404)

    return Response(
        audio_file.read(),
        mimetype=audio_file.content_type or "audio/wav",
    )


@app.route("/logout")
@flask_login.login_required
def logout():
    """Log the user out."""
    flask_login.logout_user()
    return redirect(url_for("login"))


@app.route("/sounds/<sound_id>/delete", methods=["POST"])
@flask_login.login_required
def delete(sound_id):
    """delete the current recording"""
    sound = db.sounds.find_one({"_id": ObjectId(sound_id)})

    if sound and sound.get("audio_file_id"):
        fs.delete(sound["audio_file_id"])

    db.sounds.delete_one({"_id": ObjectId(sound_id)})

    return redirect(url_for("home"))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)

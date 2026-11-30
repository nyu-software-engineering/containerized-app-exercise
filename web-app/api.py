from flask import Blueprint, current_app, jsonify, request

import session_store
from validation import validate_audio_file

api = Blueprint("api", __name__, url_prefix="/api")


@api.route("/sessions", methods=["POST"])
def create_session():
    """Handle file upload and create a new session"""
    file = request.files.get("audio")
    mime_type, error = validate_audio_file(file)
    if error:
        return jsonify({"error": error}), 400

    session_id = session_store.create_pending_session(
        current_app.db,
        current_app.fs,
        file,
        mime_type,
        label=request.form.get("label"),
    )
    return jsonify({"id": session_id}), 201


@api.get("/sessions")
def list_sessions():
    """List all sessions with summary information"""
    sessions = session_store.list_sessions(current_app.db)
    return jsonify(sessions), 200


@api.get("/sessions/<session_id>")
def get_session(session_id):
    """Get detailed information about a specific session"""
    session = session_store.get_session(current_app.db, session_id)
    if session is None:
        return jsonify({"error": "Session not found"}), 404
    return jsonify(session), 200


@api.get("/stats")
def get_stats():
    """ "Get overall statistics across all sessions"""
    stats = session_store.get_stats(current_app.db)
    return jsonify(stats), 200

def _file_size(file):
    """Check the size of an uploaded file in bytes"""

    file.seek(0, 2)
    size = file.tell()
    file.seek(0)
    return size


def _is_webm(header):
    """Check if an uploaded file is a WebM file based on its magic number."""

    return header[:4] == b"\x1a\x45\xdf\xa3"


def _is_mp4(header):
    """Check if an uploaded file is an MP4 file based on its magic number."""
    return header[4:8] == b"ftyp"


SIGNATURES = {"audio/webm": _is_webm, "audio/mp4": _is_mp4}
ALLOWED_TYPES = set(SIGNATURES.keys())


def _matches_signature(file, mime_type):
    """Check if the uploaded file matches its MIME type based on its magic number."""

    header = file.read(20)
    file.seek(0)
    return SIGNATURES[mime_type](header)


def validate_audio_file(file):
    """Check an uploaded audio file."""

    if file is None or file.filename == "":
        return None, "No file provided"

    mime_type = file.mimetype
    if mime_type not in ALLOWED_TYPES:
        return (
            None,
            f"Invalid file type: {mime_type}. Allowed types are: {', '
            .join(sorted(ALLOWED_TYPES))}",
        )

    if _file_size(file) == 0:
        return None, "Audio file is empty"

    if not _matches_signature(file, mime_type):
        return None, f"File content does not match its MIME type: {mime_type}"

    return mime_type, None

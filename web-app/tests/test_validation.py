import io
from werkzeug.datastructures import FileStorage
from validation import validate_audio_file

WEBM = b"\x1a\x45\xdf\xa3" + b"\x00" * 20
MP4 = b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 20


def make_file(data, filename, content_type):
    return FileStorage(
        stream=io.BytesIO(data), filename=filename, content_type=content_type
    )


def test_validate_webm():
    file = make_file(WEBM, "test.webm", "audio/webm")
    result = validate_audio_file(file)
    assert result == ("audio/webm", None)


def test_validate_mp4():
    file = make_file(MP4, "test.mp4", "audio/mp4")
    result = validate_audio_file(file)
    assert result == ("audio/mp4", None)


def test_validate_empty_field():
    result = validate_audio_file(None)
    assert result == (None, "No file provided")


def test_validate_empty_file():
    file = make_file(b"", "empty.webm", "audio/webm")
    result = validate_audio_file(file)
    assert result == (None, "Audio file is empty")


def test_validate_invalid_type():
    file = make_file(b"invalid", "test.txt", "text/plain")
    result = validate_audio_file(file)
    assert result == (
        None,
        "Invalid file type: text/plain. Allowed types are: audio/mp4, audio/webm",
    )


def test_emptyfilename():
    file = make_file(WEBM, "", "audio/webm")
    result = validate_audio_file(file)
    assert result == (None, "No file provided")


def test_validate_rejects_renamed_file():
    file = make_file(WEBM, "test.webm", "audio/mp4")
    result = validate_audio_file(file)
    assert result == (None, "File content does not match its MIME type: audio/mp4")


def test_validate_rejects_mismatched_format():
    file = make_file(MP4, "test.webm", "audio/webm")
    result = validate_audio_file(file)
    assert result == (None, "File content does not match its MIME type: audio/webm")


def test_validate_webm_with_codec_param():
    file = make_file(WEBM, "test.webm", "audio/webm;codecs=opus")
    assert validate_audio_file(file) == ("audio/webm", None)


def test_validate_rewinds_stream():
    file = make_file(WEBM, "test.webm", "audio/webm")
    validate_audio_file(file)
    assert file.stream.read() == WEBM

"""Verify word timestamps without downloading a speech model."""

from types import SimpleNamespace
from unittest.mock import patch

from transcribe import Transcriber


def test_transcribe_two_recordings_with_one_model():
    word = SimpleNamespace(word=" Um", start=0.1, end=0.4)
    segment = SimpleNamespace(text=" Um", words=[word])
    with patch("transcribe.WhisperModel") as model:
        model.return_value.transcribe.return_value = (
            [segment],
            SimpleNamespace(duration=1.5),
        )
        transcriber = Transcriber()
        for audio in ["first.wav", "second.wav"]:
            result = transcriber.transcribe(audio)
            assert result == {
                "transcript": "Um",
                "duration_sec": 1.5,
                "words": [{"word": "Um", "start": 0.1, "end": 0.4}],
            }
            args, options = model.return_value.transcribe.call_args
            assert args == (audio,)
            assert options["word_timestamps"] is True
        model.assert_called_once_with("base.en", device="cpu", compute_type="int8")

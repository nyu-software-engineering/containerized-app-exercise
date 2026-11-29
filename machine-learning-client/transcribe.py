from faster_whisper import WhisperModel


class Transcriber:
    """Reuse one English speech model across recording sessions."""

    def __init__(self, model_path="base.en"):
        self.model = WhisperModel(model_path, device="cpu", compute_type="int8")

    def transcribe(self, audio):
        """Transcribe an audio path or binary stream and return times in seconds."""
        segments, info = self.model.transcribe(
            audio,
            language="en",
            initial_prompt="Um, well, uh, I mean, um, I guess, uh, maybe.",
            word_timestamps=True,
        )
        transcript = []
        words = []
        for segment in segments:
            transcript.append(segment.text.strip())
            for word in segment.words:
                words.append(
                    {
                        "word": word.word.strip(),
                        "start": float(word.start),
                        "end": float(word.end),
                    }
                )

        return {
            "transcript": " ".join(transcript),
            "words": words,
            "duration_sec": info.duration,
        }

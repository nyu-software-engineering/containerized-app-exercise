"""Speech metrics for a transcribed practice session."""

PAUSE_THRESHOLD_SECONDS = 1.5


def detect_pauses(words):
    """Return start, end, and duration for gaps of at least 1.5 seconds.

    The words must be in transcript order and have start and end timestamps
    in seconds.
    """
    pauses = []
    for previous_word, next_word in zip(words, words[1:]):
        start = previous_word["end"]
        end = next_word["start"]
        duration = round(end - start, 9)
        if duration >= PAUSE_THRESHOLD_SECONDS:
            pauses.append({"start": start, "end": end, "duration": duration})

    return pauses

"""Speech metrics for a transcribed practice session."""

import string

FILLER_WORDS = {"um", "uh", "er", "ah", "like", "basically", "actually", "literally"}
FILLER_PHRASES = {"you know", "kind of", "sort of"}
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


def mark_fillers(words):
    """Return annotated word copies and a count for each detected filler."""
    marked = []
    tokens = []
    for word in words:
        entry = word.copy()
        entry["is_filler"] = False
        marked.append(entry)
        tokens.append(word["word"].strip().lower().strip(string.punctuation + "“”‘’…—"))

    counts = {}
    for index, token in enumerate(tokens):
        filler = token
        if token not in FILLER_WORDS:
            filler = " ".join(tokens[index : index + 2])
            if filler not in FILLER_PHRASES:
                continue
            marked[index + 1]["is_filler"] = True
        marked[index]["is_filler"] = True
        counts[filler] = counts.get(filler, 0) + 1
    return marked, counts


def calculate_metrics(words, duration_sec):
    """Calculate session metrics using the full recording duration in seconds."""
    marked, counts = mark_fillers(words)
    total = sum(counts.values())
    wpm = 0.0
    filler_per_min = 0.0
    if duration_sec > 0:
        wpm = round(len(words) * 60 / duration_sec, 1)
        filler_per_min = round(total * 60 / duration_sec, 1)
    return {
        "words": marked,
        "filler_counts": counts,
        "filler_total": total,
        "filler_per_min": filler_per_min,
        "wpm": wpm,
        "pauses": detect_pauses(words),
    }

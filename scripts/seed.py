import os
import random
from datetime import datetime, timedelta, timezone

from pymongo import MongoClient

SAMPLE_LABEL_PREFIX = "Sample session"
NUM_SESSIONS = 8
PAUSE_THRESHOLD_SECONDS = 1.5

SINGLE_FILLERS = ["um", "uh", "er", "ah", "like", "basically", "actually", "literally"]
PHRASE_FILLERS = ["you know", "kind of", "sort of"]

FILLER_CHOICES = (
    ["um"] * 4
    + ["like"] * 3
    + ["uh"] * 2
    + ["basically", "actually", "literally", "er", "ah"]
    + PHRASE_FILLERS
)
NORMAL_WORDS = (
    "today i want to talk about how our team built this project we started with "
    "a simple idea and then tested it with real users the results were better than "
    "expected because the design is clear and the code is reliable next we plan to "
    "improve speed add more features and share what we learned with everyone who "
    "wants to practice speaking in front of an audience"
).split()


def build_session(index, total, now, rng):
    progress = index / max(total - 1, 1)
    target_rate = 9.0 - 6.0 * progress + rng.uniform(-0.6, 0.6) 
    target_wpm = rng.randint(125, 160)
    minutes = rng.uniform(2.0, 4.0)

    n_normal = int(target_wpm * minutes)
    n_fillers = max(1, round(target_rate * minutes))
    base = 60 / target_wpm  

    tokens = [(NORMAL_WORDS[i % len(NORMAL_WORDS)], False) for i in range(n_normal)]
    filler_counts = {}
    for _ in range(n_fillers):
        filler = rng.choice(FILLER_CHOICES)
        filler_counts[filler] = filler_counts.get(filler, 0) + 1
        position = rng.randint(1, len(tokens) - 1)
        for offset, word in enumerate(filler.split()):
            tokens.insert(position + offset, (word, True))

    pause_after = set(rng.sample(range(10, len(tokens) - 1), rng.randint(0, 3)))
    words = []
    clock = 0.3
    for position, (word, is_filler) in enumerate(tokens):
        start = clock
        end = start + base * 0.6 * rng.uniform(0.8, 1.2)
        words.append(
            {
                "word": word,
                "start": round(start, 2),
                "end": round(end, 2),
                "is_filler": is_filler,
            }
        )
        clock = end + base * 0.4 * rng.uniform(0.5, 1.5)
        if position in pause_after:
            clock += rng.uniform(1.6, 3.0)

    pauses = []
    for previous, following in zip(words, words[1:]):
        duration = round(following["start"] - previous["end"], 2)
        if duration >= PAUSE_THRESHOLD_SECONDS:
            pauses.append(
                {
                    "start": previous["end"],
                    "end": following["start"],
                    "duration": duration,
                }
            )

    duration_sec = words[-1]["end"]
    transcript = " ".join(word["word"] for word in words)
    filler_total = sum(filler_counts.values())
    created_at = (now - timedelta(days=2 * (total - 1 - index))).replace(
        hour=18, minute=rng.randint(0, 59), second=0, microsecond=0
    )

    return {
        "created_at": created_at,
        "label": f"{SAMPLE_LABEL_PREFIX} {index + 1}",
        "status": "done",
        "mime_type": "audio/webm",
        "duration_sec": round(duration_sec, 2),
        "transcript": transcript[0].upper() + transcript[1:] + ".",
        "words": words,
        "filler_counts": filler_counts,
        "filler_total": filler_total,
        "filler_per_min": round(filler_total / (duration_sec / 60), 2),
        "wpm": round(len(words) / (duration_sec / 60), 1),
        "pauses": pauses,
        "processed_at": created_at + timedelta(minutes=1),
        "error": None,
    }


def build_sessions(now=None, count=NUM_SESSIONS, seed=42):
    now = now or datetime.now(timezone.utc)
    rng = random.Random(seed)
    return [build_session(i, count, now, rng) for i in range(count)]


def main():
    uri = os.environ.get("MONGO_URI", "mongodb://localhost:27017/")
    db_name = os.environ.get("MONGO_DB_NAME", "filler_word_coach")
    sessions = MongoClient(uri)[db_name]["sessions"]

    removed = sessions.delete_many({"label": {"$regex": f"^{SAMPLE_LABEL_PREFIX}"}})
    result = sessions.insert_many(build_sessions())
    print(
        f"Removed {removed.deleted_count} old sample sessions, "
        f"inserted {len(result.inserted_ids)} in '{db_name}.sessions'."
    )


if __name__ == "__main__":
    main()
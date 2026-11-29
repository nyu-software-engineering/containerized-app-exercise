"""Messiness scoring for Rate My Desk."""

# PLACEHOLDER: proposed weights, pending team confirmation
# names must match the YOLO labels exactly
OBJECT_WEIGHTS = {
    "banana": 15,
    "apple": 15,
    "orange": 15,
    "sandwich": 15,
    "pizza": 15,
    "donut": 15,
    "cake": 15,
    "bowl": 10,
    "backpack": 10,
    "handbag": 10,
    "bottle": 8,
    "cup": 8,
    "wine glass": 8,
    "fork": 8,
    "knife": 8,
    "spoon": 8,
    "scissors": 5,
    "book": 4,
    "remote": 4,
    "cell phone": 3,
}

# PLACEHOLDER: proposed score formula settings, pending team confirmation
MAX_SCORE = 100
OBJECT_SHARE = 0.6
CLUTTER_SHARE = 0.4

# PLACEHOLDER: proposed tier cutoffs, pending team confirmation
# each tier is listed with its highest score, from cleanest to messiest
TIER_THRESHOLDS = [
    ("Monk", 15),
    ("Tidy", 35),
    ("Lived-in", 60),
    ("Chaos", 80),
    ("Crime Scene", 100),
]


def compute_score(counts, negative_space=None):
    """Return a messiness score from 0 to 100, where higher is messier.

    Unlisted objects add 0. Without negative_space, only objects affect the score.
    """
    total = sum(OBJECT_WEIGHTS.get(name, 0) * count for name, count in counts.items())
    object_points = min(total, MAX_SCORE)
    if negative_space is None:
        return object_points

    clutter = (1 - negative_space) * MAX_SCORE
    return round(OBJECT_SHARE * object_points + CLUTTER_SHARE * clutter)


def get_tier(score):
    """Return the tier name for a score from 0 to 100.

    A score on a cutoff stays in the lower tier.
    """
    if not 0 <= score <= MAX_SCORE:
        raise ValueError(f"Score must be from 0 to {MAX_SCORE}.")
    return next(name for name, highest in TIER_THRESHOLDS if score <= highest)

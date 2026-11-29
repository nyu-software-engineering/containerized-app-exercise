"""Tests for the 1.5-second pause detection cutoff."""

import pytest

from metrics import detect_pauses


@pytest.mark.parametrize(
    ("next_word_start", "expected_pauses"),
    [
        (3.49, []),
        (3.50, [{"start": 2.0, "end": 3.50, "duration": 1.50}]),
    ],
    ids=["1.49-seconds-ignored", "1.50-seconds-counted"],
)
def test_detect_pauses_at_cutoff(next_word_start, expected_pauses):
    """A pause starts at the previous word's end and includes the cutoff."""
    words = [
        {"word": "hello", "start": 1.75, "end": 2.0, "is_filler": False},
        {
            "word": "again",
            "start": next_word_start,
            "end": 3.75,
            "is_filler": False,
        },
    ]

    assert detect_pauses(words) == expected_pauses

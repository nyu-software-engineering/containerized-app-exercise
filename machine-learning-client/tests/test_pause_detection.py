"""Tests for the pause cutoff and pauses reported in session metrics."""

import pytest

from metrics import calculate_metrics, detect_pauses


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


def test_calculate_metrics_reports_multiple_pauses():
    """Report both long gaps in order and skip the short gap."""
    words = [
        {"word": "I", "start": 0.0, "end": 0.3},
        {"word": "want", "start": 2.0, "end": 2.3},
        {"word": "to", "start": 2.5, "end": 2.7},
        {"word": "practice", "start": 4.7, "end": 5.2},
    ]

    assert calculate_metrics(words, 5.2)["pauses"] == [
        {"start": 0.3, "end": 2.0, "duration": 1.7},
        {"start": 2.7, "end": 4.7, "duration": 2.0},
    ]

"""Check session metrics against the team's labeled transcripts."""

import json
from pathlib import Path

import pytest

from metrics import calculate_metrics

FIXTURES = Path(__file__).parent / "fixtures" / "expected.json"
CLIPS = json.loads(FIXTURES.read_text())


@pytest.mark.parametrize("name", CLIPS)
def test_reference_counts_and_rates(name):
    clip = CLIPS[name]
    words = []
    for index, text in enumerate(clip["script"].split()):
        words.append({"word": text, "start": index * 0.5, "end": index * 0.5 + 0.3})

    result = calculate_metrics(words, 30)
    assert result["filler_counts"] == clip["filler_counts"]
    assert result["filler_total"] == clip["filler_total"]
    assert result["filler_per_min"] == clip["filler_total"] * 2
    assert result["wpm"] == len(words) * 2


def test_phrase_highlights_both_words():
    words = [
        {"word": "You", "start": 0, "end": 0.2},
        {"word": "know,", "start": 0.3, "end": 0.6},
        {"word": "today", "start": 0.7, "end": 1},
    ]
    result = calculate_metrics(words, 1)
    assert result["filler_counts"] == {"you know": 1}
    assert [word["is_filler"] for word in result["words"]] == [True, True, False]
    assert all("is_filler" not in word for word in words)


def test_empty_recording():
    result = calculate_metrics([], 0)
    assert result["words"] == []
    assert result["wpm"] == result["filler_per_min"] == result["filler_total"] == 0

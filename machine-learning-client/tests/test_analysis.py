"""Tests for analysis.py"""

import numpy as np
import pytest

import analysis


def test_compute_stats():
    """Check that audio statistics are calculated"""
    samples = np.ones(16000, dtype=np.float32)

    stats = analysis.compute_stats(samples)

    assert stats["duration_sec"] == 1.0
    assert stats["avg_loudness_db"] == 0.0
    assert stats["max_loudness_db"] == 0.0
    assert stats["min_loudness_db"] == 0.0


def test_compute_stats_empty_audio():
    """Check that empty audio raises an error"""
    samples = np.array([], dtype=np.float32)

    with pytest.raises(ValueError, match="Audio is empty"):
        analysis.compute_stats(samples)

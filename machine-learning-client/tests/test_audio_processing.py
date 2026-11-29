"""Tests for audio processing functions."""

import numpy as np
import pytest

from main import analyze_audio
from main import transform_audio, apply_genre


def test_analyze_audio():
    """Test that audio analysis returns all expected features."""
    sample_rate = 22050
    duration = 3

    audio = np.random.randn(sample_rate * duration) * 0.1
    features = analyze_audio(audio, sample_rate)

    assert "tempo" in features
    assert "spectral_centroid" in features
    assert "spectral_bandwidth" in features
    assert "zero_crossing_rate" in features
    assert "rms_energy" in features

    for value in features.values():
        assert isinstance(value, float)
        assert np.isfinite(value)


@pytest.mark.parametrize(
    "instrument",
    ["percussion", "bass", "melody", "atmosphere"],
)
def test_transform_audio(instrument):
    """Test that each instrument produces valid audio."""
    sample_rate = 22050
    audio = np.random.randn(sample_rate * 2) * 0.1

    transformed = transform_audio(audio, sample_rate, instrument)

    assert len(transformed) > 0
    assert np.all(np.isfinite(transformed))


@pytest.mark.parametrize("genre", ["ambient", "lofi", "electronic", "experimental"])
def test_apply_genre(genre):
    """Test that each genre effect produces valid audio."""
    sample_rate = 22050
    audio = np.random.randn(sample_rate * 2) * 0.1

    transformed = apply_genre(audio, sample_rate, genre)

    assert len(transformed) > 0
    assert np.all(np.isfinite(transformed))
    assert np.max(np.abs(transformed)) <= 0.95 + 1e-6

"""Audio analysis: loudness statistics and YAMNet sound classification"""

# pylint: disable=no-member
import os
import subprocess
from collections import (
    defaultdict,
)  # Regular Python dict raises an error for nonexistent keys
from functools import lru_cache

import mediapipe as mp
import numpy as np

# Configuration values for YAMNet
SAMPLE_RATE = 16000  # Per second
WINDOW_SEC = 0.1  # How often loudness is measured
FLOOR = 1e-4  # So silence doesn't produce -infinity
TOP_N = 5  # Returns only the top 5 highest-scoring sounds
MODEL_PATH = os.environ.get("YAMNET_MODEL_PATH", "models/yamnet.tflite")


def load_audio(path):
    """Decode any audio file (webm, mp4, wav, etc.) to mono 16 kHz floats"""
    # Run FFmpeg, display error-level messages, use supplied audio file, output 32-bit audio,
    # convert to mono, set output rate to 16kHz, send to standard output
    command = [
        "ffmpeg",
        "-v",
        "error",
        "-i",
        path,
        "-f",
        "f32le",
        "-ac",
        "1",
        "-ar",
        str(SAMPLE_RATE),
        "pipe:1",
    ]

    # Run the command outside of Python, grab FFmpeg's output, and deal with errors directly
    result = subprocess.run(command, capture_output=True, check=False)
    if result.returncode != 0:
        message = result.stderr.decode(errors="replace").strip()
        raise ValueError(f"Could not decode audio: {message}")

    # Interprets FFmpeg's output as an array of numbers from 32 bit number samples
    return np.frombuffer(result.stdout, dtype=np.float32)


def compute_stats(samples, sample_rate=SAMPLE_RATE):
    """Return duration and loudness (dB) statistics for an audio array"""
    if len(samples) == 0:
        raise ValueError("Audio is empty")

    # Divide audio into short windows and calculate each window's RMS amplitude
    # This lets us measure loudness across the recording rather than per sample
    window = max(
        1, int(sample_rate * WINDOW_SEC)
    )  # How many samples in a 0.1s window? Never 0
    frames = np.array_split(samples, max(1, len(samples) // window))
    rms = np.array([np.sqrt(np.mean(frame**2)) for frame in frames])
    decibels = 20 * np.log10(np.maximum(rms, FLOOR))
    return {
        "duration_sec": round(len(samples) / sample_rate, 2),
        "avg_loudness_db": round(float(decibels.mean()), 1),
        "max_loudness_db": round(float(decibels.max()), 1),
        "min_loudness_db": round(float(decibels.min()), 1),
    }


@lru_cache(maxsize=1)
def get_classifier():
    """Load the YAMNet classifier once, and prevent reloading"""
    # Configure MediaPipe's audio classifier to use the YAMNet model
    options = mp.tasks.audio.AudioClassifierOptions(
        # Tell MediaPipe where the YAMNet model file is stored
        base_options=mp.tasks.BaseOptions(model_asset_path=MODEL_PATH),
        #  Grab all classification results
        max_results=-1,
        # Specify the input as an audio clip, not a livestream
        running_mode=mp.tasks.audio.RunningMode.AUDIO_CLIPS,
    )
    return mp.tasks.audio.AudioClassifier.create_from_options(options)


def classify_sounds(samples, top_n=TOP_N):
    """Return the top sounds by average confidence across the clip"""

    # Convert NumPy audio samples into audio format used by MediaPipe
    audio = mp.tasks.components.containers.AudioData.create_from_array(
        samples.copy(), SAMPLE_RATE
    )

    # Run YAMNet classifier on the clip
    windows = get_classifier().classify(audio)

    if not windows:
        return []  # Very short clips can produce no windows

    totals = defaultdict(float)

    # Add each sound category's scores across all results
    for window in windows:
        for category in window.classifications[0].categories:
            totals[category.category_name] += category.score

    # Sort categories by their scores, and keep the highest-scoring ones
    top = sorted(totals.items(), key=lambda item: item[1], reverse=True)[:top_n]
    return [{"name": n, "score": round(t / len(windows), 4)} for n, t in top]


def analyze(path):
    """Return (stats, sounds) for the audio file at `path`"""
    samples = load_audio(path)
    return compute_stats(samples), classify_sounds(samples)
